# Running MechVerify-COF

The CPU checks use curated evidence. The model experiments also require an inference runtime.

## GitHub Actions

1. Open **Actions** and select **COF Pilot Checks**.
2. Select **Run workflow**, choose `main` and start the run. Enable Actions if GitHub prompts you.
3. Open the completed job to inspect the unit tests, non-LLM baseline and structured sanity check.
4. Download the JSON reports from the `cof-cpu-pilot-reports` artifact.

Pushes to `main` and pull requests also trigger these checks. The workflow runs the CPU controls and stores reports as artifacts.

## CPU checks in Google Colab

```python
!git clone https://github.com/bao-yutian/MechVerify-COF.git
%cd MechVerify-COF
%pip -q install -r requirements-paper.txt
!python -m unittest discover -s tests -v
!python -m mechverify inspect
!python -m mechverify evaluate --strategy structured
```

If you already cloned the repository, use the existing checkout and skip the clone command.

## Local CPU checks

Use Python 3.10 or later:

```bash
git clone https://github.com/bao-yutian/MechVerify-COF.git
cd MechVerify-COF
python -m pip install -r requirements-paper.txt
python -m unittest discover -s tests -v
python -m mechverify evaluate --strategy always-supported
python -m mechverify evaluate --strategy structured
```

## Qwen and API experiments

Open the [paper audit notebook in Colab](https://colab.research.google.com/github/bao-yutian/MechVerify-COF/blob/main/notebooks/MechVerify_Paper_Audit.ipynb) to run Qwen in the notebook runtime. The first experiment compares Qwen's answer with a catalyst-specific BET lookup. A GPU can speed up inference. Colab availability varies.

The CLI command `python -m mechverify evaluate --strategy llm` uses an OpenAI-compatible API and requires the endpoint, model name and credentials described in the README.

## Interpreting pilot scores

The original 15 cases cover three papers. The evidence for paper U was checked at abstract level. The structured checker measures agreement on manually encoded claims. Use separate paper-level test cases to evaluate generalization. Keep private PDFs, unpublished DFT data, access tokens and API keys out of public notebooks and commits.
