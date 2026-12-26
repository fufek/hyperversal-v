# Literature catalogue: scientific agents, proof certificates, and Max-Cut (2025–2026)

Snapshot prepared 2026-12-26. This is a focused, non-exhaustive catalogue, not a systematic review. Bibliographic metadata and publication status should be rechecked before protocol freeze. Where no journal/conference DOI was identified in the sources reviewed, an arXiv identifier or official competition specification is supplied instead.

## A. Agentic scientific research and reproducibility

### 1. ScienceAgentBench
- **Citation:** Ziru Chen et al., “ScienceAgentBench: Toward Rigorous Assessment of Language Agents for Data-Driven Scientific Discovery,” ICLR 2025.
- **Identifier:** arXiv:2410.05080; DOI: [10.48550/arXiv.2410.05080](https://doi.org/10.48550/arXiv.2410.05080).
- **Method:** 102 computational tasks derived from 44 peer-reviewed papers in four disciplines; expert validation; generated Python programs evaluated by execution and multiple metrics.
- **Reported limitation/result:** strongest evaluated agent solved 32.4% of tasks independently in the reported setting; the paper emphasizes that isolated task success is not end-to-end scientific automation.
- **HYPERVERSAL relevance:** a template for task-level evaluation, executable artifacts, expert-authored rubrics, and contamination controls.
- **Caveat:** benchmark task access, revisions and 2026 verified dataset updates must be checked before using it. Do not copy task data without respecting per-task licenses.
- **Links:** [ICLR paper](https://proceedings.iclr.cc/paper_files/paper/2025/hash/f12b4df26344f3be803c06b555252efe-Abstract-Conference.html), [official repository](https://github.com/OSU-NLP-Group/ScienceAgentBench).

### 2. FIRE-Bench
- **Citation:** Zhen Wang et al., “FIRE-Bench: Evaluating Agents on the Rediscovery of Scientific Insights,” arXiv, 2026.
- **Identifier:** arXiv:2602.02905; DOI: [10.48550/arXiv.2602.02905](https://doi.org/10.48550/arXiv.2602.02905).
- **Method:** agents receive a high-level question derived from a published ML study and must explore, design experiments, implement, execute and support conclusions with empirical evidence.
- **Reported limitation/result:** the authors report under-50 F1 for even the strongest evaluated agents, with high run-to-run variance and recurring experimental-design/evidence/reasoning failures.
- **HYPERVERSAL relevance:** full-cycle rediscovery and repeated-run variance should be measured, not just final answer quality.
- **Caveat:** arXiv preprint; benchmark protocol and version should be pinned before comparison.
- **Link:** [arXiv](https://arxiv.org/abs/2602.02905).

### 3. ResearchClawBench
- **Citation:** Wanghan Xu et al., “ResearchClawBench: A Benchmark for End-to-End Autonomous Scientific Research,” arXiv, 2026.
- **Identifier:** arXiv:2606.07591; DOI: [10.48550/arXiv.2606.07591](https://doi.org/10.48550/arXiv.2606.07591).
- **Method:** 40 tasks across 10 scientific domains, each grounded in a published paper; related literature and raw data are provided while the target paper is hidden; expert-curated weighted rubrics evaluate rediscovery.
- **Reported limitation/result:** the reported best autonomous agent average is 21.5 against a 50-point target-paper match anchor; results indicate current agents remain far from reliable rediscovery.
- **HYPERVERSAL relevance:** hidden-target evaluation, expert rubrics, and scoring that distinguishes matching the target from going beyond it.
- **Caveat:** arXiv preprint; reported scores are benchmark- and rubric-specific, not universal capability measures.
- **Link:** [arXiv](https://arxiv.org/abs/2606.07591).

### 4. AgentActionBench / NLPCC 2026 Shared Task 11
- **Citation:** Hanhua Hong, Yizhi Li, Gia Huy Luu, Jian Yang, Ming Zhou, Chenghua Lin, “Overview of the NLPCC 2026 Shared Task 11: Agent-Based Experiment Reproduction from Scientific Papers,” 2026.
- **Identifier:** arXiv:2609.11117; DOI: [10.48550/arXiv.2609.11117](https://doi.org/10.48550/arXiv.2609.11117).
- **Method:** process-oriented reproduction benchmark; 150 papers (120 ML, 30 AI4Science); MCP-based action recorder; paper-specific rubrics and human-annotated subset.
- **Reported limitation/result:** execution is identified as a major bottleneck; rubric augmentation is compared with human annotations.
- **HYPERVERSAL relevance:** capture action traces and protocol adherence, not just final repositories.
- **Caveat:** arXiv/shared-task overview; verify accepted proceedings metadata and dataset access terms before adoption.
- **Link:** [arXiv](https://arxiv.org/abs/2609.11117).

### 5. Robin: a multi-agent system for automating scientific discovery
- **Citation:** Ali E. Ghareeb et al., “A multi-agent system for automating scientific discovery,” *Nature* 655, 497–505 (2026).
- **DOI:** [10.1038/s41586-026-10652-y](https://doi.org/10.1038/s41586-026-10652-y).
- **Method:** literature and data-analysis agents iteratively generate hypotheses, propose experiments, analyze experimental results and update hypotheses in experimental biology.
- **Contribution:** a lab-in-the-loop demonstration involving in-vitro validation and follow-up analysis.
- **HYPERVERSAL relevance:** useful case study for the boundary between computational research automation and physical laboratory validation.
- **Caveat:** a domain-specific biological workflow; it does not establish that general-purpose autonomous agents can independently validate arbitrary scientific claims.
- **Link:** [Nature article](https://www.nature.com/articles/s41586-026-10652-y).

## B. SAT proof certificates and independent checking

### 6. SAT Competition 2025 proof requirements and checker pipelines
- **Source:** official SAT Competition 2025 output/proof specification.
- **Identifier:** no DOI; competition technical specification.
- **Method:** UNSAT submissions in the Main track must provide a proof file; the competition documents checker pipelines including DPR, GRAT, VeriPB and verified LRAT/LPR checking with cake_lpr.
- **HYPERVERSAL relevance:** a practical external acceptance target for SAT UNSAT certificates.
- **Caveat:** the competition page describes several distinct proof formats and checker pipelines. LRAT, LPR, DRAT and GRAT are not interchangeable labels. The proposed custom decision-tree certificate is not automatically an LRAT/GRAT certificate.
- **Links:** [proof/output requirements](https://satcompetition.github.io/2025/output.html), [verified LRAT/LPR checker paper (PDF)](https://satcompetition.github.io/2025/downloads/checkers/cakelpr.pdf), [GRAT checker proposal (PDF)](https://satcompetition.github.io/2025/downloads/checkers/grat.pdf).

### 7. GRAT: a formally verified (UN)SAT proof checker
- **Author:** Peter Lammich.
- **Source:** SAT Competition 2025 checker proposal / technical description; no DOI identified.
- **Method:** accepts DRAT input; an unverified preprocessing stage produces GRAT certificates, which are checked by a formally verified Isabelle/HOL-derived checker.
- **HYPERVERSAL relevance:** an external verification path with a comparatively small trusted checker base.
- **Caveat:** do not call the repository's internal proof checker “GRAT”. Integration must invoke the actual toolchain and record tool version, input formula digest, proof digest and checker result.
- **Link:** [GRAT proposal](https://satcompetition.github.io/2025/downloads/checkers/grat.pdf).

## C. Max-Cut benchmark methodology

### 8. MaxCutBench
- **Citation:** Ankur Nath and Alan Kuhnle, “MaxCutBench: Revisiting and Benchmarking Graph Neural Networks for Maximum Cut,” *Transactions on Machine Learning Research*, 2025.
- **Identifier:** [OpenReview discussion](https://openreview.net/forum?id=322PpCG4X8); no DOI identified in the sources reviewed.
- **Method:** unified interface for 16 traditional and learning-based algorithms on selected hard graph instances.
- **Reported finding:** classical local-search methods can outperform several highly cited GNN heuristics on objective value, generalization, inference time and scalability in the studied setting.
- **HYPERVERSAL relevance:** include classical baselines and avoid assuming learned methods are superior.
- **Caveat:** findings depend on selected instance families and implementations; re-run under controlled budgets before generalizing.
- **Links:** [paper](https://mlanthology.org/tmlr/2025/nath2025tmlr-maxcutbench/), [code/data](https://github.com/ankurnath/MaxCut-Bench).

### 9. A comprehensive benchmark of an Ising machine on the Max-Cut problem
- **Citation:** Salwa Shaglel, Markus Kirsch, Marten Winkler, Christian Münch, Stefan Walter, Fritz Schinkel, Martin Kliesch, *New Journal of Physics* 28, 104602 (2026).
- **DOI:** [10.1088/1367-2630/ae7823](https://doi.org/10.1088/1367-2630/ae7823).
- **Method:** comparison of Fujitsu Digital Annealer versions with selected MQLib heuristics and published D-Wave/QIS3 results; over 2,000 MQLib graphs; wall-clock budgets and repeated seeds.
- **Reported finding:** the Digital Annealer is competitive in the tested setup; the paper explicitly discusses instance selection, runtime calibration, hardware asymmetry and reproducibility data.
- **HYPERVERSAL relevance:** especially useful for designing fair budgets, reporting actual wall-clock time, and retaining per-instance/per-seed raw data.
- **Caveat:** comparisons with results reported by other papers are not the same as running all solvers on identical hardware. The paper's own limitations should be retained when interpreting cross-architecture comparisons.
- **Links:** [journal article](https://iopscience.iop.org/article/10.1088/1367-2630/ae7823), [arXiv preprint](https://arxiv.org/abs/2507.22117).

## Synthesis for HYPERVERSAL

The strongest design signal across these sources is convergence on **verifiable process evidence**: expert-grounded tasks, hidden targets or held-out instances, execution traces, repeated trials, explicit resource accounting, independent proof checkers, and raw data publication. These sources do not show that current agents can reliably conduct autonomous science without human oversight. They support measuring narrower, falsifiable capabilities.

The SAT and Max-Cut workstreams should remain technically distinct: SAT can provide machine-checkable proof artifacts for finite CNF instances; heuristic Max-Cut studies usually provide empirical objective values and statistical comparisons, not proof of optimality unless an exact solver or certificate independently establishes it.


## D. Very recent proof-certificate development (December 2026)

### 10. Succinct Certificates for Boolean Unsatisfiability: Tiny LRAT Proofs using STARKs
- **Author:** Guy Katz.
- **Identifier:** arXiv:2612.12743 (8 December 2026); DOI: [10.48550/arXiv.2612.12743](https://doi.org/10.48550/arXiv.2612.12743).
- **Method:** transforms an LRAT proof into a non-interactive STARK argument using a dedicated algebraic intermediate representation for checking reverse unit propagation; long proofs are chunked and recursively combined.
- **Reported result:** TinyLRAT certifies 118 of 125 CaDiCaL proofs completed within five minutes in a random sample of 400 SAT Competition instances; the paper reports certificates of hundreds of kilobytes and verification from milliseconds to seconds, while proof generation is substantially more expensive.
- **HYPERVERSAL relevance:** a promising advanced follow-on to conventional LRAT checking: compare standard independently checked LRAT against succinct cryptographic arguments, keeping proof-generation cost and trusted assumptions explicit.
- **Caveat:** arXiv preprint published only days before this literature snapshot. It is not a replacement for a conventional proof checker until the implementation, security assumptions, soundness argument, and independent reproduction have been reviewed. The reported sample is not a universal performance guarantee.
- **Link:** [arXiv:2612.12743](https://arxiv.org/abs/2612.12743).

## Update to the recommended sequence

The immediate SAT target should remain **standard LRAT/LPR or GRAT accepted by an external checker**. TinyLRAT/STARK is a valuable second-stage research candidate, not a reason to bypass the simpler trusted verification pipeline. In the full-cycle benchmark, measure proof size, proof-generation time, verification time, memory, checker/toolchain provenance, and explicit cryptographic assumptions separately.
