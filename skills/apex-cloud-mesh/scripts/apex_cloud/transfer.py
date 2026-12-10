from __future__ import annotations

import hashlib
from collections.abc import Iterator
from pathlib import Path


class ChunkedTransfer:
    DEFAULT_CHUNK_SIZE = 64 * 1024

    @classmethod
    def read_chunks(
        cls, file_path: str | Path, chunk_size: int = DEFAULT_CHUNK_SIZE
    ) -> Iterator[tuple[int, bytes, str]]:
        p = Path(file_path)
        if not p.is_file():
            raise FileNotFoundError(f"File not found: {file_path}")

        chunk_index = 0
        with open(p, "rb") as f:
            while True:
                data = f.read(chunk_size)
                if not data:
                    break
                chunk_hash = hashlib.sha256(data).hexdigest()
                yield chunk_index, data, chunk_hash
                chunk_index += 1

    @classmethod
    def assemble_chunks(
        cls, chunks: list[tuple[int, bytes, str]], output_path: str | Path
    ) -> tuple[int, str]:
        p = Path(output_path)
        p.parent.mkdir(parents=True, exist_ok=True)

        sorted_chunks = sorted(chunks, key=lambda x: x[0])
        total_hasher = hashlib.sha256()
        total_bytes = 0

        with open(p, "wb") as f:
            for idx, data, chunk_hash in sorted_chunks:
                actual_chunk_hash = hashlib.sha256(data).hexdigest()
                if actual_chunk_hash != chunk_hash:
                    raise ValueError(f"Corrupted chunk at index {idx}")
                f.write(data)
                total_hasher.update(data)
                total_bytes += len(data)

        return total_bytes, total_hasher.hexdigest()
