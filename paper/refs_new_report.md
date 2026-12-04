# Verification report for refs_new.bib

Checked against `references.bib` first. Two requested items were already there and were not added again (see items 4 and 7).

| # | Requested key | Status | Key to cite |
|---|---|---|---|
| 1 | kramer2020analytics | Verified | kramer2020analytics |
| 2 | lin2020fddsavings | Verified | lin2020fddsavings |
| 3 | fddbarriers | Verified (LBNL report, not a journal paper) | fddbarriers |
| 4 | ashrae2021g36 | Already in references.bib | **ashrae2021g36** (existing) |
| 5 | zhang2022g36savings | Verified | zhang2022g36savings |
| 6 | aarts2004ambient | Verified (bibliographic data); full text not read | aarts2004ambient |
| 7 | wang2020rlbuildings | Already in references.bib | **wang2020rlreview** (existing) |
| 8 | drgona2020mpc | Verified | drgona2020mpc |
| 9 | kahneman2011thinking | Verified | kahneman2011thinking |
| 10 | bendale2015openworld | Verified | bendale2015openworld |
| 11 | dietterich2017robust | Verified | dietterich2017robust |
| 12 | functionaltest | Verified (Katipamula et al. 2003) | functionaltest |
| 13 | alarmmgmt | Verified (ASHRAE conference paper, no DOI) | alarmmgmt |
| 14 | g36occstandby | Verified | g36occstandby |

---

### 1. kramer2020analytics — verified: yes
- **Source:** Crossref record for DOI 10.1007/s12053-019-09790-2: Energy Efficiency 13(3):537–549. It went online in 2019, and the issue is dated 2020. I also read the full text of the LBNL accepted manuscript on eScholarship (escholarship.org/uc/item/7697z6m8).
- **What it says:** The paper uses Smart Energy Analytics Campaign data covering more than 400 M sq ft, 73 organisations and more than 5,200 buildings. EMIS users who reported savings had a median of 7%/yr ($0.19/sq ft), and FDD users had 10% against 1% for energy information systems. For 35 owners the median costs were $0.03/sq ft base, $0.02/sq ft/yr software and $0.03/sq ft/yr labour. FDD costs more than EIS but also saves more.
- **On staff time and acting on findings** (accepted-manuscript wording): the abstract says facility teams face "an overwhelming amount of data" that "does not typically lead to insights, corrective actions, and energy savings unless it is stored, organized, analyzed, and prioritized in automated ways". Other points from the text:
  - O&M staff-time constraints can push reviews down to once a month.
  - In-house labour is "a significant portion of overall EMIS costs".
  - FDD users implemented the most findings when MBCx service providers helped them analyse and prioritise faults. Across a portfolio, "FDD fault alerts can number in the hundreds or even thousands", so they need filtering and prioritising.
  - Service providers widen access for owners who would otherwise lack "in-house staff time or expertise".
  - The paper also notes that BAS alarms flag out-of-range points but "fall well short" of optimising the system.

### 2. lin2020fddsavings — verified: yes
- **Source:** Crossref record for DOI 10.1016/j.buildenv.2019.106505 (Building and Environment 168, 106505, 2020). Abstract taken from Semantic Scholar.
- **What it says:** 26 organisations using FDD across 550 buildings (97 M sq ft) had median savings of 8%. From 27 FDD users, median costs per monitoring point were $8 base software, $2.7/yr recurring software and $8/yr labour, with a median deployment of about 1,300 points. The paper also proposes a method and an initial AHU fault dataset for benchmarking FDD algorithm performance, and tests three sample algorithms against it.

### 3. fddbarriers — verified: yes (grey literature: LBNL/DOE report)
- **Chosen source:** Kramer, Lin, Granderson, Curtin, Crowe, Tang, *Synthesis of Year Three Outcomes in the Smart Energy Analytics Campaign*, LBNL, Sept. 2019. I downloaded the full PDF from buildings.lbl.gov (the URL is in the .bib) and read it. I found no DOI for the Year 3 report. The Year 2 synthesis does have one (OSTI, 10.2172/1545159).
- **What it says (verbatim):**
  - Section 3.3: "Three of the most significant barriers to successful EMIS software and MBCx process implementation include the following: • Lack of staff time to review the EMIS dashboards and reports, and to investigate and implement findings, as well as challenges getting operation staff to accept and use EMIS as a tool • Difficulty making the business case to management to fund the EMIS • Lack of metering in place, data quality problems, and problems integrating data into the EMIS."
  - Background: "a common challenge is the lack of staff time to review the EMIS dashboards and reports, and to investigate and implement recommended findings. Staff may experience data overload if their EMIS is not configured properly, or if there is not enough automation of the analytics… the EMIS itself does not directly produce savings, but requires action upon the analytic results."
  - Also: FDD alerts "can number in the hundreds or even thousands". Median in-house labour is 9 h/month/building for FDD and 1 h for EIS. Median savings are 9% (FDD) and 4% (EIS).
- **Caveat:** These are qualitative findings from technical assistance to campaign partners. The report does not measure what fraction of findings went unaddressed, so don't cite it for a percentage. If you want a peer-reviewed citation, item 1 (kramer2020analytics) contains the same prioritisation and staff-time points in shorter form.

### 4. ashrae2021g36 — already exists
- `references.bib` already has `@book{ashrae2021g36, ... publisher={ASHRAE}, address={Atlanta, GA}, year={2021}}`. I added no duplicate, so cite the existing key.

### 5. zhang2022g36savings — verified: yes
- **Source:** Crossref record for DOI 10.1080/19401493.2021.2021286 (J. Building Performance Simulation 15(2):215–236, 2022; author list confirmed). Abstract taken from Semantic Scholar.
- **What it says:** The authors compare G36 sequences with a set of baseline sequences representing existing practice. The case is a multi-zone VAV system with terminal reheat in a medium office, simulated in Spawn of EnergyPlus (envelope in EnergyPlus; HVAC and controls in Modelica), with parametric studies. G36 gave a wide range of HVAC energy savings, averaging 31%.

### 6. aarts2004ambient — verified: yes (bibliographic data); full text not read
- **Source:** Crossref record for DOI 10.1109/MMUL.2004.1261101 (IEEE MultiMedia 11(1):12–19, 2004; sole author E. Aarts). DBLP record journals/ieeemm/Aarts04.
- **What it says:** From the abstract and indexing summaries, the article reviews the ambient-intelligence vision and its relation to multimedia. It describes electronic environments embedded in everyday surroundings that use context awareness and natural interaction in place of explicit device operation, and it argues that technology will not be the limiting factor.
- **Caveat:** I could not access the full text, so I have not confirmed the exact list of AmI properties often attributed to Aarts (embedded, context-aware, personalised, adaptive, anticipatory). Use it for the general definition of AmI, and check the paper before quoting any specific property list.

### 7. wang2020rlbuildings — already exists
- It is in `references.bib` as **wang2020rlreview** (Wang & Hong, Applied Energy 269:115036, 2020, doi 10.1016/j.apenergy.2020.115036). I added no duplicate.

### 8. drgona2020mpc — verified: yes
- **Source:** Crossref record for DOI 10.1016/j.arcontrol.2020.09.001 (Annual Reviews in Control 50:190–232, 2020; 11 authors confirmed). The paper is open access (CC BY).
- **What it says:** It is a broad tutorial and review of building MPC covering formulations, model types, solvers and tools, how to handle uncertainty, implementation architectures in SCADA/BAS, and a practical deployment workflow. It stresses that MPC has proven energy and emissions benefits, but real-world use is still at an early stage. It also calls for standardised performance assessment.

### 9. kahneman2011thinking — verified: yes
- **Source:** Open Library ISBN record 9780374275631 (*Thinking, Fast and Slow*, Farrar, Straus and Giroux, 2011, 499 pp.).
- **What it says:** This is the book that popularised the "System 1" (fast, automatic, intuitive) versus "System 2" (slow, deliberate, effortful) model of cognition. It fits as an analogy for a fast always-on rule layer combined with a slower deliberative LLM layer.

### 10. bendale2015openworld — verified: yes
- **Source:** Crossref record for DOI 10.1109/CVPR.2015.7298799 (CVPR 2015, pp. 1893–1902). arXiv:1412.5687. Abstract taken from Semantic Scholar.
- **What it says:** The paper formally defines *open world recognition*: deployed systems must detect inputs from unknown or unseen categories, add new classes incrementally, and manage "open space risk". It introduces the Nearest Non-Outlier (NNO) algorithm and an evaluation protocol, tested on ImageNet. Cite it for the point that a closed set of fault classes or rules will meet novel conditions it was never designed for.

### 11. dietterich2017robust — verified: yes
- **Source:** Crossref record for DOI 10.1609/aimag.v38i3.2756 (AI Magazine 38(3):3–24, 2017). I read the abstract from Crossref.
- **What it says:** High-stakes AI (the abstract explicitly mentions managing the power grid) must be robust to "known unknowns", which are uncertainties the system models explicitly, and "unknown unknowns", which are aspects of the world its models do not capture. The paper reviews eight robustness ideas and argues they need more attention.

### 12. functionaltest — verified: yes
- **Chosen source:** Katipamula, Brambley, Luskay (2003), "Automated Proactive Techniques for Commissioning Air-Handling Units", *J. Solar Energy Engineering* 125(3):282–291, doi 10.1115/1.1591800. Bibliographic data from Crossref; abstract from the PNNL publication page. This is the classic peer-reviewed paper on automated or proactive AHU commissioning from the PNNL group.
- **What it says:** Many buildings are still not properly commissioned despite capable BASs. The authors present procedures to automatically and continuously commission AHU economizer and outdoor-air ventilation functions, and argue that automated proactive tools cut commissioning cost and time and help fixes persist. The abstract also mentions automatically correcting problems by reconfiguring controls.
- **Caveat:** "Proactive" here means the tool deliberately exercises the system rather than waiting passively for symptoms. The abstract does not spell out the exact actuator-forcing procedure, so I have not confirmed the forced-state details from the full text.
- **Other options:**
  - Parsaei, Markus, Gunay, O'Brien, Moromisato, Bursill (2025), "A proactive fault detection and diagnostics method for zone-level auto-commissioning in VAV AHUs", *Energy and Buildings* 344:116027, doi 10.1016/j.enbuild.2025.116027. The bibliographic data is verified on Crossref, but I could not read the abstract. A search summary says it uses on-demand automated tests to isolate VAV airflow and heating faults. It is very relevant and from an Energy and Buildings venue, but recent and less cited. It is not in the .bib.
  - Xu, Haves & Kim (2005), "Model-based automated functional testing…" in ASHRAE Transactions. I confirmed the title and authors, but not the volume or pages, so it is not in the .bib.

### 13. alarmmgmt — verified: yes (conference paper, no DOI)
- **Source:** Li, Aziz, Cochran, Lasternas, "Building Automation System Alarm Management for Operation and Maintenance Decision Making". I read the author manuscript PDF (hanli1.com), which confirms the title, authors (Carnegie Mellon CBPD) and abstract. A standards-library record (ndls.org.cn) gives the venue as the 2018 (ASHRAE) Winter Conference, Chicago, conference paper CH-18-C001. Crossref has no DOI for it.
- **What it says:**
  - The abstract states: "BAS usually generates an excessive amount of alarms every day. The lack of actionable information from those alarms makes it very challenging for building operators to take actions."
  - One BAS on the CMU campus produced more than 610,000 alarms over 2010–2016. Many were zone-temperature abnormal/normal toggles caused by poor rule definitions. Facility managers "choose to acknowledge them without any further inspection… if not just ignore them".
  - The paper combines operator interviews with a data-mining framework that filters and prioritises alarms.
- **Caveats:** This is a conference paper, not a journal paper, and it does not use the phrase "alarm fatigue". I found no peer-reviewed *journal* study of BAS alarm overload. The only other candidate is a 2026 *Data in Brief* dataset of periodic BMS alarms (Verdière, Marié, Knecht, vol. 68, 113193, doi 10.1016/j.dib.2026.113193), which is verified on Crossref but whose content I did not read, so it is not in the .bib. For process-industry alarm management, `references.bib` already has `isa182`.

### 14. g36occstandby — verified: yes
- **Source:** Crossref record for DOI 10.1016/j.apenergy.2021.117987 (Applied Energy 306:117987, 2022; authors confirmed). Abstract details from the RePEc/IDEAS listing and the TechRxiv preprint (10.36227/techrxiv.14773140).
- **What it says:** In a side-by-side field experiment in commercial-building rooms, three occupancy-sensing technologies were integrated into real-time occupancy-based HVAC control (setback when vacant). Weekly-averaged HVAC energy savings were 17–24%, and daily savings depended on sensor accuracy and weather. Thermal comfort and perceived air quality stayed acceptable, with more than 80% satisfaction.
- **Caveat:** The paper evaluates occupancy-based or occupant-centric control in general, not the G36 "occupied-standby" mode by name. A related report I did not add is PNNL's *Energy Savings for Occupancy-Based Control (OBC) of Variable-Air-Volume (VAV) Systems* (Zhang, Lutes, Liu, Brambley, 2013), doi 10.2172/1063080, verified on Crossref.

---
**Notes:** The full .bib file uses the keys you asked for. `functionaltest`, `alarmmgmt`, `fddbarriers` and `g36occstandby` are generic keys, so you may want to rename them (e.g. `katipamula2003proactive`, `li2018basalarm`, `kramer2019seacyear3`, `kong2022occ`). No other files were modified.
