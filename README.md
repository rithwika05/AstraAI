# AstraAI - Prompt Engineering Powered Assistant

AstraAI is a production-quality college mini project that demonstrates how carefully engineered prompts can adapt one AI interface to three different tasks: question answering, text summarization, and creative content generation.

The application works with the OpenAI API when a key is configured and automatically switches to a local rule-based engine when it is not. This makes live demonstrations reliable even without internet access or API credits.

## Objective

The objective is to design and implement a responsive web-based AI assistant that:

- demonstrates multiple prompt-engineering strategies;
- provides useful AI-driven interactions through a beginner-friendly interface;
- records prompt history and user feedback in local JSON files;
- remains functional through an offline fallback engine; and
- can be run locally or deployed easily on Render.

## Features

- Three assistant modes: question answering, summarization, and creative writing
- Three engineered system prompts for every mode
- Intelligent prompt-style selection based on the requested task
- Short, bullet-point, and ELI5 summary styles
- Story, poem, essay, caption, and blog-introduction formats
- Optional OpenAI Responses API integration
- Offline knowledge, extractive summarization, and creative generation
- Responsive glassmorphism interface with animations and loading shimmer
- Character counter and 12,000-character server-side limit
- Copy-to-clipboard, clear chat, and `Ctrl/Command + Enter` shortcut
- Prompt history sidebar stored in `history.json`
- Helpful/not-helpful feedback stored in `feedback.json`
- Validation and graceful handling of API, network, and server failures

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11+, Flask |
| AI | OpenAI Responses API (optional), local fallback engine |
| Frontend | HTML5, CSS3, Vanilla JavaScript |
| Storage | JSON files |
| Production server | Gunicorn |
| Deployment | Render |

## Folder Structure

```text
AstraAI/
|-- app.py
|-- requirements.txt
|-- README.md
|-- Procfile
|-- render.yaml
|-- .gitignore
|-- feedback.json
|-- history.json
|-- templates/
|   `-- index.html
`-- static/
    |-- style.css
    `-- script.js
```

## Installation

1. Install Python 3.11 or later.
2. Open a terminal in the project folder.
3. Create a virtual environment:

   ```bash
   python -m venv .venv
   ```

4. Activate it.

   Windows PowerShell:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   macOS/Linux:

   ```bash
   source .venv/bin/activate
   ```

5. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

## Running Locally

The offline demo needs no configuration:

```bash
python app.py
```

Open `http://127.0.0.1:5000` in a browser.

To enable cloud-generated answers, set an OpenAI API key before starting:

Windows PowerShell:

```powershell
$env:OPENAI_API_KEY="your_api_key_here"
$env:OPENAI_MODEL="gpt-5-mini"
python app.py
```

macOS/Linux:

```bash
export OPENAI_API_KEY="your_api_key_here"
export OPENAI_MODEL="gpt-5-mini"
python app.py
```

Never commit an API key to Git.

## API Routes

| Method | Route | Purpose |
|---|---|---|
| GET | `/` | Render the web application |
| POST | `/ask` | Validate a prompt and generate a response |
| POST | `/feedback` | Store helpful/not-helpful feedback |
| GET | `/history` | Return saved prompt history |

Example `/ask` request:

```json
{
  "prompt": "Explain prompt engineering",
  "mode": "question",
  "summary_style": "short",
  "creative_type": "story"
}
```

## Prompt Engineering Explanation

A system prompt defines the role, priorities, tone, and output behavior of an AI model. AstraAI stores three prompt styles for each function:

### Question Answering

1. **Formal educational assistant** - accurate, structured, academic responses.
2. **Beginner-friendly explainer** - simple language, examples, and minimal jargon.
3. **Detailed analytical response** - step-by-step reasoning, context, and limitations.

### Summarization

1. **Concise summary** - a compact paragraph preserving essential meaning.
2. **Bullet key points** - scannable facts, decisions, and outcomes.
3. **ELI5 summary** - simplified language for a new learner.

### Creative Writing

1. **Imaginative storyteller** - vivid details, voice, and narrative structure.
2. **Professional writer** - polished organization, tone, grammar, and flow.
3. **Social-media creator** - an energetic hook and concise audience-focused text.

The summarization prompt is chosen directly from the selected summary style. Creative captions use the social-media prompt, while longer creative formats use a suitable professional or imaginative prompt. Question mode varies its style to demonstrate how role instructions change the response.

## Architecture

```text
Browser Interface
       |
       | HTTP/JSON
       v
Flask Routes and Validation
       |
       v
Prompt Strategy Selector
       |
       +--------------------+
       |                    |
       v                    v
OpenAI Responses API   Offline Fallback Engine
       |                    |
       +---------+----------+
                 |
                 v
        Response + JSON Storage
```

## Deployment on Render

1. Push this folder to a GitHub repository.
2. Sign in to [Render](https://render.com) and choose **New + > Blueprint**.
3. Connect the repository. Render detects `render.yaml`.
4. Optionally enter `OPENAI_API_KEY` in the service environment variables.
5. Click **Apply** and wait for the build to complete.
6. Open the public Render URL.

The included configuration installs `requirements.txt` and starts:

```bash
gunicorn app:app
```

Note: Render's ephemeral filesystem can reset local JSON data after a redeploy or service restart. For long-term production storage, replace JSON files with PostgreSQL.

## Presentation Content - 10 Slides

### Slide 1 - Title

**AstraAI: AI Assistant Development Using Prompt Engineering**

- College Major Project
- Responsive AI assistant built with Flask
- Presented by: *Student Name / Register Number / Department*

### Slide 2 - Problem Statement

- Users need different response styles for learning, summarizing, and creating.
- A generic prompt often gives inconsistent or poorly formatted output.
- Many AI demos fail when internet access or API credits are unavailable.
- AstraAI solves these issues with task-specific prompts and an offline fallback.

### Slide 3 - Objective

- Build one web interface for three AI functions.
- Demonstrate how system prompts control role, tone, detail, and format.
- Provide a modern and accessible user experience.
- Preserve history and collect feedback for future evaluation.
- Support simple local execution and cloud deployment.

### Slide 4 - Core Features

- Question answering for general and educational topics
- Short, bullet-point, and beginner-friendly summaries
- Stories, poems, essays, captions, and blog introductions
- Prompt history, character count, copy, clear chat, and keyboard shortcut
- Feedback collection and automatic offline fallback

### Slide 5 - Tech Stack

- Backend: Python 3.11 and Flask
- AI: OpenAI Responses API plus local fallback algorithms
- Frontend: HTML, CSS, and Vanilla JavaScript
- Storage: JSON
- Deployment: Gunicorn and Render

### Slide 6 - Prompt Engineering

- Each mode has three engineered system prompts.
- Prompts define role, expected behavior, tone, and output constraints.
- Summary style is mapped to concise, bullet, or ELI5 instructions.
- Creative format influences storyteller, professional, or social style.
- Prompt specialization improves relevance and consistency.

### Slide 7 - System Architecture

- Browser sends a validated JSON request to Flask.
- Flask selects the mode and engineered system prompt.
- If an API key exists, the OpenAI Responses API is called.
- If unavailable or unsuccessful, the local fallback generates the answer.
- History and feedback are saved to separate JSON files.

### Slide 8 - User Interface / Screenshots

- Screenshot 1: Futuristic landing page and three mode cards
- Screenshot 2: Question-answer response with prompt strategy label
- Screenshot 3: Bullet summary and loading animation
- Screenshot 4: Mobile layout with prompt-history drawer
- Highlight glassmorphism, gradients, responsive layout, and feedback buttons.

### Slide 9 - Challenges and Solutions

- **API availability:** solved with a reliable offline fallback.
- **Different output needs:** solved with nine specialized system prompts.
- **Long input:** solved with client and server validation.
- **Storage safety:** solved with thread-safe, locked JSON writes.
- **Responsive design:** solved with grid, flexible layouts, and mobile breakpoints.

### Slide 10 - Conclusion

- AstraAI proves that prompt engineering is a practical software-design skill.
- One model can support very different tasks through clear instructions.
- The project combines AI concepts, backend development, frontend design, and deployment.
- Future work can add user accounts, a database, voice input, multilingual support, streaming, and analytics.

## Future Enhancements

- PostgreSQL storage and user authentication
- Streaming responses and multi-turn conversations
- Speech-to-text and text-to-speech
- Multilingual prompt templates
- Administrator feedback analytics dashboard
- Automated prompt evaluation and A/B testing
- File and PDF summarization

## Academic Note

The source code includes comments around important logic so the implementation can be explained during project evaluation or viva. The offline engine is deliberately readable and dependency-light, making the contrast between deterministic algorithms and cloud language models easy to demonstrate.
