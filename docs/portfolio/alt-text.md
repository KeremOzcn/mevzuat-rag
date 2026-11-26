# Image descriptions

Use these descriptions wherever the posting interface supports alternative text, or in an accompanying accessible description. The PDF also retains selectable text for its written content; the unchanged app screenshot has a separate description below.

## Cover / slide 1

AI engineering, with evidence. Kerem Ozcan’s portfolio links three layers: a structured IBM AI Engineering study archive, seven public Kaggle case studies consisting of six standalone studies and a DPO extension, and Mevzuat RAG, a separate local research application for Turkish legislation. Prepared 26 November 2026.

## Slide 2

Mevzuat RAG’s saved English interface from 12 November 2026. A conversation on the left asks about explicit consent under Article 3 of Turkey’s Law No. 6698. The answer includes a numbered citation; the right-hand source card shows the Turkish statutory quotation and an official-text link. Below, the pipeline is official PDFs, BGE-M3 and Chroma retrieval, Qwen2.5 generation, and source review. This is a local research demonstration over a downloaded five-statute snapshot, not legal advice.

## Slide 3

A saved 46-question RAG evaluation dated 8 November 2026 separates retrieval and answer behavior. The expected statute and article appeared in the top five for all 41 answerable questions. The gate released 25 and withheld 16 of those questions. All five out-of-corpus questions were declined. Citation bindings resolved for the 25 released answers; independent legal faithfulness was not scored, and the semantic reviewer used the generator’s local model.

## Slide 4

Two paired bar charts with zero baselines. Satellite classification on 2,524 source-scene-held-out test tiles: CNN macro F1 0.845 and spatial CNN-Transformer 0.931, scale zero to one. German-English Multi30k translation on 1,000 test pairs: GRU case-insensitive corpus BLEU 11.09 and Transformer 20.61, scale zero to 30. The models differ in capacity; each study uses one seed, and satellite runtime variation and unverified geographic overlap are disclosed.

## Slide 5

Two separate OPT-350M adapter studies. CodeAlpaca instruction tuning uses 0.24 percent trainable parameters, lowers test response NLL from 1.935 to 1.661, and verifies a fresh-base adapter reload. UltraFeedback uses a new SFT adapter followed by DPO with a frozen reference. Length-normalized pair-likelihood preference changes from 33 of 64 to 34 of 64 test pairs; chosen-response NLL worsens from 1.966 to 2.022. These metrics do not establish generated-response quality.

## Slide 6

Three task-specific studies. Fraud detection ranks 100 alerts in 56,746 chronological test transactions: 58 labeled fraud cases found, 42 false alerts and 16 of 74 fraud cases missed; a separate validation-fixed threshold produces 112 alerts. CartPole compares an online-target baseline and lagged-target DQN over three training seeds and equal 20,000-step budgets: mean test returns 9.4 and 235.5. Aircraft classification reaches 72 percent accuracy on 50 test images; the separate BLIP captions have unvalidated quality.

## Slide 7

Seven clickable Kaggle notebook titles: satellite CNN versus Transformer, German-English translation, LoRA instruction tuning, SFT versus DPO, fraud review budgets, CartPole target networks, and aircraft damage and caption reliability. A note gives the Mevzuat RAG GitHub source address and identifies the application as a local demo. Course, dataset and model attribution and AI assistance are acknowledged.

## Full-resolution English screenshot

Mevzuat RAG local research interface, with conversation on the left and sources on the right. The user asks for the Turkish definition of explicit consent under Article 3 of Law No. 6698 and an English explanation. The response quotes the definition and cites source one. The source card shows the Turkish quotation and an official-text link. The interface identifies a local Qwen2.5:7b model and a five-statute corpus. Its footer says this is a demonstration, not legal advice, and amendments are not monitored automatically.

## Full-resolution Turkish screenshot

The same local Mevzuat RAG interface with a Turkish question asking how explicit consent is defined under KVKK. The answer cites the definition and source one; the source card displays the Article 3 Turkish passage and an official-text link. This is a saved curated demonstration, not a broad legal-accuracy benchmark.

## Existing demo video description

A genuine saved browser recording, 63.84 seconds long, with editorial captions beneath the original viewport. It shows a Turkish definition question, a follow-up, conversation reset, an English explanation with a statutory source, and a refusal for an outside-corpus VAT question. The accompanying showcase notes preserve wording and source-review caveats; this is a curated flow rather than a broad accuracy test. The video was copied without transcoding or editing for this package.
