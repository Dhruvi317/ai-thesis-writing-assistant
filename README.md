# AI Thesis Writing Assistant

## Project Overview

The AI Thesis Writing Assistant is a Python-based web application designed to help students organize academic research and prepare thesis drafts.

The application currently provides thesis structure generation, abstract drafting, citation formatting, academic language suggestions, and basic text analysis.

## Technologies Used

- Python
- Flask
- Pandas
- NLTK
- HTML and CSS
- JSON

## Features

- **Thesis Outline Generator:** Creates a structured outline based on the research topic.
- **Abstract Generator:** Drafts an abstract using the research objective and methodology.
- **AI Chapter Content Creator:** Generates draft chapter content from the topic and key points.
- **Literature Review Assistant:** Extracts and summarizes important sentences from uploaded research documents.
- **Citation Generator:** Formats reference details in APA and IEEE styles.
- **Academic Writing Improver:** Suggests wording improvements using predefined rules.
- **Text Analysis:** Calculates word count, sentence count, and average sentence length.

## Current Limitations

- Generated academic content may require manual editing and fact-checking.
- Citation details should be verified against the original publications.
- The Literature Review Assistant currently uses extractive summarization rather than generating new research findings.
- Advanced language generation and document export may require further development, depending on the current implementation.

## Disclaimer

This tool supports academic writing and research organization. Review generated content for accuracy, verify sources, and follow your institution's academic integrity guidelines.
## Installation and Setup

1. Install Python 3.11 or later.
2. Clone or download this repository.
3. Open the project folder in VS Code.
4. Create and activate a virtual environment.
5. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

6. Run the application:

   ```bash
   python app.py
   ```

7. Open `http://127.0.0.1:5000` in your browser.

## Project Structure

```text
AI-Thesis-Writing-Assistant/
├── app.py
├── requirements.txt
├── templates/
│   └── index.html
└── data/
    └── templates.json
```

## Internship Task Link

Add the original task or internship project link here:

[Insert your internship task URL]

## Current Limitations

The current version uses template-based generation and rule-based academic language suggestions. Full Generative AI integration, advanced NLP processing, literature review assistance, and document export are planned improvements.

## Disclaimer

Generated content should be reviewed for accuracy. Verify references and research claims against original sources before academic use.

## Author

Dhruvi
