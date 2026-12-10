"""Legal Caption Formatting Engine.

Generates standard court captions with formatted party boxes,
docket number blocks, and document titles for Federal and State litigation.
"""
from __future__ import annotations

from typing import List, Optional


class CourtCaptionGenerator:
    """Generates official jurisdiction-compliant court captions."""

    @classmethod
    def format_federal_caption(
        cls,
        court_name: str,
        plaintiffs: List[str],
        defendants: List[str],
        case_no: str,
        document_title: str,
        judge_name: Optional[str] = None,
        demand_jury_trial: bool = True,
    ) -> str:
        """Renders standard Federal District Court caption."""
        if not plaintiffs or not any(str(p).strip() for p in plaintiffs):
            raise ValueError("plaintiffs must be a non-empty list of party names")
        if not defendants or not any(str(d).strip() for d in defendants):
            raise ValueError("defendants must be a non-empty list of party names")
        lines: List[str] = [
            court_name.upper().center(70),
            "",
            f"{plaintiffs[0]}," if len(plaintiffs) == 1 else f"{plaintiffs[0]}, et al.,",
            "                  Plaintiff(s),",
            "         v.                                 )  CIVIL NO. " + case_no,
            f"{defendants[0]}," if len(defendants) == 1 else f"{defendants[0]}, et al.,",
            "                  Defendant(s).            )  " + (f"JUDGE: {judge_name}" if judge_name else ""),
            "___________________________________________)  " + (document_title.upper()[:35]),
        ]

        if len(document_title) > 35:
            lines.append("                                            )  " + document_title.upper()[35:70])

        if demand_jury_trial:
            lines.extend([
                "                                            )",
                "                                            )  **DEMAND FOR JURY TRIAL**",
            ])
        lines.append("___________________________________________)")
        lines.append("")

        return "\n".join(lines)

    @classmethod
    def format_state_family_or_circuit_caption(
        cls,
        state_circuit_court_name: str,
        first_party: str,
        first_party_role: str,  # Plaintiff / Petitioner
        second_party: str,
        second_party_role: str,  # Defendant / Respondent
        case_no: str,
        document_title: str,
        hearing_date: Optional[str] = None,
        hearing_time: Optional[str] = None,
        presiding_judge: Optional[str] = None,
    ) -> str:
        """Renders State Circuit or Family Court caption with hearing date blocks."""
        lines: List[str] = [
            state_circuit_court_name.upper().center(70),
            "STATE OF HAWAII".center(70),
            "",
            f"{first_party},                             )  FC-D NO. {case_no}",
            f"                  {first_party_role},          )",
            "         vs.                               )  " + document_title.upper()[:35],
            f"{second_party},                             )",
            f"                  {second_party_role}.         )  " + (f"DATE: {hearing_date}" if hearing_date else ""),
            "___________________________________________)  " + (f"TIME: {hearing_time}" if hearing_time else ""),
        ]
        if presiding_judge:
            lines.append(f"                                            )  JUDGE: {presiding_judge}")
        lines.append("___________________________________________)")
        lines.append("")

        return "\n".join(lines)
