package main

import (
	"crypto/sha256"
	"crypto/sha512"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io/fs"
	"math"
	"os"
	"path/filepath"
	"regexp"
	"runtime"
	"sort"
	"strings"
	"sync"
	"time"
)

type Finding struct {
	File    string  `json:"file"`
	Line    int     `json:"line"`
	Kind    string  `json:"kind"`
	Entropy float64 `json:"entropy,omitempty"`
}

type ScanReport struct {
	Engine        string    `json:"engine"`
	Target        string    `json:"target"`
	Workers       int       `json:"workers"`
	FilesScanned  int       `json:"files_scanned"`
	FindingsCount int       `json:"findings_count"`
	ElapsedUS     float64   `json:"elapsed_us"`
	Findings      []Finding `json:"findings"`
}

type HashReport struct {
	Engine    string  `json:"engine"`
	File      string  `json:"file"`
	Bytes     int     `json:"bytes"`
	SHA256    string  `json:"sha256"`
	SHA512    string  `json:"sha512"`
	ElapsedUS float64 `json:"elapsed_us"`
}

var skipDirs = map[string]bool{
	".git": true, "__pycache__": true, ".venv": true, "venv": true,
	"node_modules": true, ".pytest_cache": true, ".mypy_cache": true, ".ruff_cache": true,
}

type namedPattern struct {
	kind string
	re   *regexp.Regexp
}

var secretPatterns = []namedPattern{
	{"github_token", regexp.MustCompile(`\bgh[pousr]_[A-Za-z0-9_]{20,}\b`)},
	{"aws_access_key", regexp.MustCompile(`\bAKIA[0-9A-Z]{16}\b`)},
	{"openai_key", regexp.MustCompile(`\bsk-[A-Za-z0-9]{20,}\b`)},
	{"private_key", regexp.MustCompile("-----" + "BEGIN [A-Z ]*PRIVATE KEY" + "-----")},
	{"jwt_token", regexp.MustCompile(`\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b`)},
}

var assignSecretRe = regexp.MustCompile(`(?i)(?:api_key|secret|token|password|passwd)\s*[:=]\s*['"]([A-Za-z0-9_/+=.-]{24,})['"]`)

func shannonEntropy(s string) float64 {
	if len(s) == 0 {
		return 0
	}
	var counts [256]int
	for i := 0; i < len(s); i++ {
		counts[s[i]]++
	}
	n := float64(len(s))
	ent := 0.0
	for _, c := range counts {
		if c > 0 {
			p := float64(c) / n
			ent -= p * math.Log2(p)
		}
	}
	return ent
}

func scanFile(path string, threshold float64) []Finding {
	info, err := os.Stat(path)
	if err != nil || info.Size() > 2_000_000 {
		return nil
	}
	raw, err := os.ReadFile(path)
	if err != nil {
		return nil
	}
	lines := strings.Split(string(raw), "\n")
	var out []Finding
	for i, line := range lines {
		for _, np := range secretPatterns {
			if np.re.MatchString(line) {
				out = append(out, Finding{File: path, Line: i + 1, Kind: np.kind})
			}
		}
		for _, m := range assignSecretRe.FindAllStringSubmatch(line, -1) {
			ent := shannonEntropy(m[1])
			if ent >= threshold {
				out = append(out, Finding{File: path, Line: i + 1, Kind: "high_entropy_secret", Entropy: math.Round(ent*1000) / 1000})
			}
		}
	}
	return out
}

func runScan(target string, threshold float64) int {
	t0 := time.Now()
	absTarget, err := filepath.Abs(target)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		return 1
	}
	var files []string
	info, err := os.Stat(absTarget)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		return 1
	}
	if !info.IsDir() {
		files = append(files, absTarget)
	} else {
		_ = filepath.WalkDir(absTarget, func(p string, d fs.DirEntry, werr error) error {
			if werr != nil {
				return nil
			}
			if d.IsDir() {
				if skipDirs[d.Name()] {
					return filepath.SkipDir
				}
				return nil
			}
			files = append(files, p)
			return nil
		})
	}
	workers := runtime.NumCPU()
	if workers < 2 {
		workers = 2
	}
	if workers > 8 {
		workers = 8
	}
	jobs := make(chan string, len(files))
	results := make(chan []Finding, len(files))
	var wg sync.WaitGroup
	for w := 0; w < workers; w++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for f := range jobs {
				if hits := scanFile(f, threshold); len(hits) > 0 {
					results <- hits
				}
			}
		}()
	}
	for _, f := range files {
		jobs <- f
	}
	close(jobs)
	wg.Wait()
	close(results)

	findings := make([]Finding, 0)
	for batch := range results {
		findings = append(findings, batch...)
	}
	sort.Slice(findings, func(i, j int) bool {
		if findings[i].File != findings[j].File {
			return findings[i].File < findings[j].File
		}
		return findings[i].Line < findings[j].Line
	})
	rep := ScanReport{
		Engine:        "native_go",
		Target:        absTarget,
		Workers:       workers,
		FilesScanned:  len(files),
		FindingsCount: len(findings),
		ElapsedUS:     math.Round(float64(time.Since(t0).Microseconds())*100) / 100,
		Findings:      findings,
	}
	enc, _ := json.MarshalIndent(rep, "", "  ")
	fmt.Println(string(enc))
	return 0
}

func runHash(path string) int {
	t0 := time.Now()
	raw, err := os.ReadFile(path)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		return 1
	}
	s256 := sha256.Sum256(raw)
	s512 := sha512.Sum512(raw)
	rep := HashReport{
		Engine:    "native_go",
		File:      path,
		Bytes:     len(raw),
		SHA256:    hex.EncodeToString(s256[:]),
		SHA512:    hex.EncodeToString(s512[:]),
		ElapsedUS: math.Round(float64(time.Since(t0).Microseconds())*100) / 100,
	}
	enc, _ := json.MarshalIndent(rep, "", "  ")
	fmt.Println(string(enc))
	return 0
}

func main() {
	if len(os.Args) < 3 {
		fmt.Fprintln(os.Stderr, "usage: go_scanner <scan|hash> <path>")
		os.Exit(2)
	}
	switch os.Args[1] {
	case "scan":
		os.Exit(runScan(os.Args[2], 4.2))
	case "hash":
		os.Exit(runHash(os.Args[2]))
	default:
		fmt.Fprintf(os.Stderr, "unknown command: %s\n", os.Args[1])
		os.Exit(2)
	}
}
