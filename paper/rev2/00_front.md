---
title: "Ambient or on demand: how should a large language model take part in building operation?"
author: Liang Zhang
affiliation: University of Arizona, Tucson, AZ 85721, USA; National Laboratory of the Rockies, Golden, CO 80401, USA
email: liangzhang1@arizona.edu
journal: Science and Technology for the Built Environment
bibliography: references.bib
---

<!-- Master text (revision 2, December 2026). Build: python experiments/analyze_v2.py && python experiments/paper_tables.py && python paper/build_stbe.py -->

# Abstract {-}

Large language models (LLMs) in building operation are mostly used on demand. In health care, ambient artificial intelligence that observes continuously and acts without a request is useful where important events are rare and expert attention is scarce, as in building operation. This study tests whether an LLM in building operation should be ambient. The same LLM, with identical tools and safety limits, was run on demand and as an ambient agent on an emulated building automation system of a large office, alone and on top of conventional automation with Guideline 36 control, fault detection and diagnosis, and functional tests, in {{AllWeeks}} simulated weeks with maintenance in the loop. Without conventional analytics the ambient LLM repaired {{V1AmbRepair}}% of the faults and the on demand LLM {{V1ReaRepair}}%. With conventional automation the two were equal on anticipated faults and on situations reported by message. On unanticipated situations without a message the ambient LLM handled {{SrcOpNoMsg}}% and the on demand LLM {{SrcCopNoMsg}}%; a second model showed a smaller difference in the same direction. Restraint was its weakness: it obeyed a false request to shut down the air handlers. An ambient LLM is recommended on top of conventional automation, with authority granted in steps.

