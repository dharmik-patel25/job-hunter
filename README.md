# job-hunter

<img width="860" height="731" alt="image" src="https://github.com/user-attachments/assets/2a34f088-4957-42f7-b970-0d09cfc545e7" />

<img width="778" height="835" alt="image" src="https://github.com/user-attachments/assets/cb821422-1820-4630-8fb4-30c770be1066" />



A CV and job checker which you can paste in your CV and a job description, and see how well they match. It runs on a local model through [Ollama](https://ollama.com), so your CV isn't sent to a hosted AI service.

For each pair you get:

- a match score from 0 to 100
- skills the job asks for that your CV shows
- skills the job asks for that your CV doesn't show
- suggested rewrites of your CV bullet points
- a short summary

## Technologies
- Python
- Streamlit
- Ollama
- pytest
- Pydantic

## Setup
I have ran this on Windows. 
You need Python 3.9 or newer and Ollama installed and running.

```bash
python -m venv .venv
pip install -r src/requirements.txt
ollama pull llama3.2
```

## Run
streamlit run src/app.py


The [examples/](examples/) folder has strong, medium and weak CVs to paste in.

```bash
OLLAMA_MODEL=<model-name> streamlit run src/app.py
```

## Tests

```bash
pytest
```

The tests use a fake model, so Ollama doesn't need to be running. They check the code around the model, not how good its answers are.

## How it works

1. The CV and job description are sent to the model with [the system prompt](prompts/system_prompt.txt).
2. Ollama is asked to reply in a fixed JSON shape.
3. The reply is validated with Pydantic. If it's invalid, the model is shown the error and gets one more try.

| File | What it does |
| --- | --- |
| [src/app.py](src/app.py) | Streamlit page |
| [src/job_analyser.py](src/job_analyser.py) | Model call, validation and retry |
| [src/tests/test_analyser.py](src/tests/test_analyser.py) | Tests |

## Why a local model (Ollama)?
- **Privacy:** a CV is personal data, so nothing leaves your machine.
- **Cost:** no API key or billing, so anyone can run it for free.
- **Trade-off:** a small local model is less accurate than a large hosted one,
  so the output is schema-constrained, validated, and the limitations are listed below.

## Limitations

- The score is the model's judgement, not a measured or calibrated number.
- The model can get skills wrong or make things up, even though the prompt tells it not to. Check every suggested bullet before using it.
- Very long inputs may be cut off by the model's context window without any warning.
- The prompt tells the model to ignore instructions inside the CV or job description, but that isn't a guarantee.

## License

[MIT](LICENSE)
