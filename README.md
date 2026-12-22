# LinguaSwitch | Translation models trained from scratch

This is a research prototype for short code-switched messages. It uses two small Transformer encoder–decoders trained in this project, plus statistical word and spelling models. Both neural networks start with random parameter values. The fitting code never loads another checkpoint. The serving process loads only the project's own saved parameters, vocabulary files and lexicon. No online translation API, external embeddings, pretrained tokenizer or pretrained language model is required.

## Deploy on Hugging Face Spaces

The [Dockerfile](Dockerfile) is a standalone installer for a noncommercial research demo. It downloads the source and both trained models from [GitHub revision 264a84d](https://github.com/AbirChakrabortty/LinguaSwitch/tree/264a84d43d7acbd5e12fbf7691d023dc93fc376f), verifies the checksums, installs CPU-only PyTorch and runs the tests. No training data, API keys or GPU are needed.

1. [Create a Space](https://huggingface.co/new-space) using **Docker**, the **Blank** template and **CPU Basic**. Choose the visibility appropriate for your demo.
2. In the Space's **Files** tab, upload [Dockerfile](https://raw.githubusercontent.com/AbirChakrabortty/LinguaSwitch/main/Dockerfile) at the repository root. Keep the filename exactly `Dockerfile` with no extension. Keep the Space's generated README with `sdk: docker` and the default port of `7860`.
3. Commit the file. When the Space is running, open **App**, select English and try `Tui chinbi nahh`. The expected result is “You won’t recognize them.” The app explains the implied object.

The Dockerfile uses the pinned revision even when built locally. GitHub changes do not automatically update a Space. For a new release, verify the new revision's manifest, update the archive URL and the expected SHA-256 of that revision's `MANIFEST.sha256`, then upload the updated Dockerfile to rebuild.

For a local Docker demo, run these commands from the repository root and open [localhost:7860](http://localhost:7860).

```sh
docker build -t linguaswitch .
docker run --rm -p 127.0.0.1:7860:7860 linguaswitch
```

The demo has no built-in authentication or rate limiting. Use sample text and avoid sending sensitive information to a public Space.

## Run the trained website

Use Python 3.12 on Linux or another machine with a supported PyTorch build. From the extracted linguaswitch directory, run the following commands.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
python -m unittest test
python server.py
```

Open http://localhost:3000 in Chrome. The application includes both trained networks. You do not need the dataset to run it. A CPU is sufficient. PORT changes the listening port. The Cloud preview uses an all-interface binding. Run only on a trusted network. This demonstration server has no production authentication or rate limiting.

The server processes text on the host, without logging message bodies or using a remote model. The browser stores the most recent 50 results and bookmarks in local storage. History from the earlier seven-language interface remains available in the same browser. Opening an older result with an unsupported target loads the input for translation into a supported language. Word hints are excluded from new history entries. Browser speech playback has been removed so that the app does not invoke a system speech model.

## What the networks learned

| Component | Training | Expected use |
|---|---|---|
| Conversation | 268,687 parameters. 49,248 training instances, including repeated examples, from original parallel patterns in dialogs.py and informal.py | Greetings, requests, travel plans, exams, classes and appointments. The target tag selects English, Hindi or Bengali. |
| Hindi–English | 904,704 parameters. 24,020 training pairs, 497 validation pairs | Experimental English drafts from Devanagari Hindi mixed with English. The training source is mainly news. |
| Hindi dictionary | Five expectation-maximization passes on word sets from 24,641 filtered pairs | Partial word hints when sentence translation is uncertain. |
| Word hints | 40,352 Samanantar triples for word association and 32,203 equal-length BanglaTLit pairs for positional spelling counts | Partial guesses for unfamiliar fragments. These corpora train the word models only. |
| Input checks | Script and word rules, a training-derived adjacent-word list, a glossary and date/time normalization | Estimated language badges and coverage checks. Detection is heuristic. |

The two neural models use two encoder blocks, two decoder blocks, four attention heads, sinusoidal positions and tied target embeddings/output weights. Widths are 64 and 96. Their combined trainable parameter count is 1,173,391. PyTorch supplies numerical operations and randomly initialized layers. The conversation network uses a 527-entry vocabulary built locally. The Hindi–English network uses two byte-pair encoding vocabularies fitted with SentencePiece on only the training sources and targets, with sizes 3,200 and 1,536.

### Informal Bengali

The conversation network learns future forms of five verbs with both tui and tumi, including affirmative, negative and question patterns. The 184 added Bengali sources each have three references and repeat six times in training. These 3,312 training instances are authored examples. No new conversational corpus was collected. The tests of these forms check known behavior and spelling normalization. They cannot establish quality on unseen dialogue.

The tokenizer treats na, nah, nahh and elongated versions as negative after selected Bengali verbs. It accepts Bengali script, joined negative endings and Romanized Bengali. The English output uses “them” for an omitted object of “recognize” and displays a context note. Including amake specifies “me” and eta specifies “it.” Hindi defaults to masculine in these examples. Input language badges come from script and vocabulary heuristics.

## Reproduce training

Use a separate copy if you want to retain the shipped checkpoints. These commands write to weights/ and lexicon.json. The first step downloads the original train/test files into ../scratch. All subsequent training uses local data.

```sh
python -m pip install -r requirements-training.txt
python train.py
python fit.py news 4
python fit.py chat 6
python -m zipfile -e LinguaSwitch-DataKit.zip ../scratch/data-check
python ../scratch/data-check/build.py
python word_model.py
python evaluate.py
python -m unittest test
```

The data kit downloads about 555 MiB, verifies file hashes and processes two source files from Samanantar, plus BanglaTLit. It also counts Aksharantar rows for the earlier dataset audit. Aksharantar is excluded from this model. Allow 2 GB or more for working files.

The run uses seed 47, AdamW with learning-rate warm-up followed by inverse square root decay, cross-entropy loss and greedy decoding. Training and validation losses appear in weights/news.json and weights/chat.json. Each .pt contains the best state dictionary according to validation loss. Machine and library differences can change the exact weights. The checkpoint files do not include optimizer state. For a longer run, increase the epoch argument. Training starts over each time.

## Dataset and evaluation

Rajvee Sheth, Himanshu Beniwal and Mayank Singh, [COMI-LINGUA](https://aclanthology.org/2025.findings-emnlp.422/), Findings of EMNLP, 2025. The [pinned source repository](https://github.com/lingo-iitgn/COMI-LINGUA/tree/f02e16a1a513cdf29cfaf20b19c007dd89d8083a) describes machine-assisted translation followed by human review. This project uses the Sentences and Annotator_1_en_translation fields. It excludes the raw prediction columns. Machine-assisted reference text is a data limitation. No model parameters or embeddings were obtained from the dataset's authors.

The original split has 24,692 training rows and 5,000 test rows. We exclude normalized duplicates, test-source overlap and unusable examples. From 24,641 rows, hold out 500 before tokenizer fitting. The 84-token cap then removes 121 training and three validation pairs. The dictionary uses the entire filtered training split. Its word coverage is not translation accuracy. It is not used to compute neural validation loss or neural test metrics.

The conversation validation set contains 300 held-out input strings, each evaluated in three target languages. Training and validation share templates and vocabulary. Exact matches here measure pattern recombination only. Templates were authored for this project and are not independently annotated. Some translations can have incorrect inflection, gender or tone. Target support outside these patterns is limited.

See evaluation.json for the separate raw-model evaluation. The news pilot uses 100 randomly sampled test rows, seed 47, one lowercased English reference per source, an 83-token source cap plus end marker and up to 90 generated tokens. Corpus BLEU and chrF are on a 0–100 scale. They are not percentages of correct translations. The evaluation uses raw greedy predictions, excluding the web application's glossary, routing and rejection logic.

### Observed results

Validation loss selected epoch six for conversation and epoch four for news. The raw news model scored 5.724 BLEU and 27.964 chrF2 on the fixed 100-sentence sample. These are weak results for open-ended translation. The dialogue model reproduced all 900 generated validation references exactly before routing checks. These strings come from the same authored patterns used in training, so this result cannot establish performance on natural conversations. The included unit tests check the application separately.

### Word model data and limitations

[Ramesh et al., Samanantar (2022)](https://aclanthology.org/2022.tacl-1.9/) provides English–Indic parallel text. The [dataset card](https://huggingface.co/datasets/ai4bharat/samanantar) specifies CC BY-NC 4.0. Keep this build for noncommercial research and retain attribution. The included preparation code joins two shards by English text and filters for language scripts, length, uniqueness and digit consistency. Some names and meanings are still mismatched. Of 41,352 candidate triples, a seeded split reserves 1,000 for diagnostics. The remaining 40,352 train six directional dictionaries from mutual best sentence-level Dice similarity with at least five occurrences. The cutoff was increased from 0.32 to 0.60 after inspecting diagnostic results. Consequently the reserved split is development data and cannot serve as an independent final test.

[BanglaTLit](https://huggingface.co/datasets/aplycaebous/BanglaTLit) lists MIT terms. After excluding missing, duplicate and overlapping rows, the preparation kit yielded 38,724 candidates. Among them 32,203 had equal word counts across scripts. We counted position-aligned words and retained 3,956 Romanized spellings supported by at least four observations with at least 85% agreement. Equal lengths do not guarantee alignment. See the kit README for sources and the exact filters in build.py.

See weights/word_report.json for directional dictionary sizes and word matches. Counts use distinct words within each sentence. Finding a word anywhere in a reference is a weak check. A high score on this measure cannot establish sentence quality. The app separately uses a hand-written glossary, greeting and name rules, and a repeated-letter spelling check. These are excluded from neural evaluation. The conversation model still uses word tokens, a short input limit and adjacent-word checks. A fragment such as `hi ami ami helllo` gives labeled Hindi word hints. `Ami ajke office jabo na` produces a full translation. Hindi first-person output may use masculine forms when the source gives no gender information.

## Limitations

Do not rely on this system for critical messages. It can mistranslate unfamiliar wording and lose details. A high sequence score does not guarantee correctness. The conversation input check uses common word pairs rather than recognition of every possible language mix. Low-coverage news inputs can produce partial word hints with the original word order. Unsupported fragments are kept visible and labeled. Preserve the distinction between generated examples, the public corpus and independently collected conversations in any future paper.

The COMI-LINGUA README lists CC BY 4.0 while its LICENSE.txt specifies CC BY-SA 4.0. Keep attribution, observe the share-alike terms for adapted data and resolve the discrepancy before public redistribution. The font and icon library are packaged with their licenses in licenses/.

## Repository contents and licensing

This repository contains original project code, trained checkpoints, evaluation reports and a data-preparation kit. It does not redistribute the downloaded source datasets.

- **Original project source code and documentation:** [MIT License](LICENSE), limited to the original project-owned portions of the files expressly listed in LICENSE. Third-party code, dependencies and incorporated materials retain their own terms. The MIT license permits commercial use of the covered original code, not necessarily the complete application with its bundled artifacts.
- **Training datasets:** The source corpora are not licensed by this project. Samanantar is listed as CC BY-NC 4.0; maintain its attribution and noncommercial restrictions. BanglaTLit lists MIT terms; retain applicable notices. COMI-LINGUA lists conflicting CC BY 4.0 and CC BY-SA 4.0 notices, as explained above; resolve that discrepancy before redistributing adapted material.
- **Trained checkpoints, tokenizers, vocabulary files, derived dictionaries, lexicon.json, evaluation artifacts and LinguaSwitch-DataKit.zip:** Excluded from the MIT grant pending a separate rights and licensing review. Do not assume that the MIT code license permits redistribution or commercial use of these artifacts. The existing research-use cautions remain in effect.
- **Third-party font and icons:** See [licenses/](licenses/) for the existing Manrope and Lucide notices. The bundled font and icon assets are excluded from this project's MIT grant.

A public repository is not by itself a blanket grant to reuse all included material.

## Deploy on Render

The live service is deployed from the `main` branch as a Docker web service using this repository's root `Dockerfile`. Render builds and deploys new commits automatically.

- App: [https://linguaswitch.onrender.com](https://linguaswitch.onrender.com)
- Render dashboard: [linguaswitch service](https://dashboard.render.com/web/srv-dckl942vcj2c73bobaqg)
- Plan: Free, Singapore region

The first request after the service has been idle may take longer while the free instance starts. The model is served by this Render app. No Hugging Face Space is required for this deployment.
