"""Assemble paper/manuscript.md from the section files in paper/rev2 (python paper/rev2/assemble.py [final])."""
import sys
from pathlib import Path

D = Path(__file__).resolve().parent
final = len(sys.argv) > 1 and sys.argv[1] == "final"
parts = ["00_front.md", "10_intro.md", "20_method.md", "30_design.md", "40_results_a.md",
         "45_second_model_final.md" if final else "45_second_model_interim.md", "50_results_b.md", "60_discussion.md", "90_back.md"]
t = "\n".join((D / p).read_text().rstrip("\n") + "\n" for p in parts)
(D.parent / "manuscript.md").write_text(t)
print("assembled", "final" if final else "interim", len(t.split()), "words incl. markup")
