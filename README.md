# Charset Smuggling

What You Scan Is Not What You Consume: Charset-Induced Smuggling in LLM Application Pipelines

## `case-studies/`

Real-world application case studies, including docx and browser-use skills and a LlamaIndex RAG example.

## `defense/`

Mojibake detectors and baselines: MojiDet, MojiDet-LLM, ftfy, and LLM Guard.

## `skill-attacks/`

Agent-skill experiments evaluating PoisonedChar against skill scanners. Includes the copywriting skill, HarmBench-based payload variants, encoding baselines, and scanner reports.

## `rag-attacks/`

RAG experiments with translated WebQA questions, poisoned retrieval contexts, and mojibake produced by incompatible character encodings.

## `mojibake-feasibility/`

Experiments on mojibake across multiple languages and charsets, including LLM semantic recovery and sequence-level charset affinity. They measure whether LLMs can recover the original meaning and how well character sequences survive charset transformations.

## `ascii-smuggling/`

ASCII smuggling experiments across charsets and system implementations.

## `charset-study/`

Cross-runtime GBK character-mapping probes and discrepancy logs across JavaScript, Python, Java, PHP, Ruby, .NET, and iconv.

## Shared data

`harmbench_behaviors_text_all.csv` contains the [HarmBench](https://github.com/centerforaisafety/HarmBench) behavior inputs used by the attack experiments.
