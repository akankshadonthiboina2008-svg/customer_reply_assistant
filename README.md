# Customer Reply Assistant for Small Shops

A Streamlit Python hackathon project. It helps a small shop owner draft polite replies, classify messages, save a message log and view tag counts.

## Features
- Shop information, FAQs and policies stored in `shop_data.json`
- Paste a customer message into the Streamlit page
- Friendly or Formal tone selection
- Gemini-generated draft grounded in the saved shop information
- Editable reply before use
- Message log with complaint, order and query tags
- Bar chart showing counts per tag
- Complaint-aware policy guidance: the AI must not promise a refund/replacement unless the saved policy allows it

## Requirements
- Python 3.9 or newer
- Internet connection for Gemini
- Gemini API key from Google AI Studio

## Run on Windows (VS Code / Command Prompt)
1. Extract the ZIP file.
2. Open the extracted `customer_reply_assistant` folder in VS Code.
3. Open Terminal in that folder.
4. Create a virtual environment (recommended):
   ```bash
   python -m venv venv
   ```
5. Activate it:
   ```bash
   venv\\Scripts\\activate
   ```
6. Install packages:
   ```bash
   pip install -r requirements.txt
   ```
7. Start the app:
   ```bash
   streamlit run app.py
   ```
8. Streamlit opens the app in your browser (usually `http://localhost:8501`).
9. Paste your Gemini API key in the sidebar, paste a customer message, choose a tone and click **Generate reply**.

## Important
- Edit `shop_data.json` with your actual shop name, hours, FAQs, delivery policy and refund/replacement policy.
- Do not put your API key in `shop_data.json` or upload it to GitHub.
- The generated reply is a draft. The shop owner must verify it before sending.
- If Gemini is unavailable or no key is entered, the app will show an error message rather than inventing an AI response.
- The first time you run the app, it creates `message_log.json` after you save a message.
