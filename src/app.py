from flask import Flask, render_template, request, jsonify
import os
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
import string
from transformers import pipeline, AutoTokenizer, AutoModelForSeq2SeqLM
import PyPDF2
import io

# Baixar recursos NLTK se necessário (rode uma vez)
nltk.download('punkt', quiet=True)
nltk.download('stopwords', quiet=True)

app = Flask(__name__)

# Inicializar pipelines do Hugging Face (carregados uma vez para eficiência)
classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")
generator_tokenizer = AutoTokenizer.from_pretrained("t5-small")
generator_model = AutoModelForSeq2SeqLM.from_pretrained("t5-small")

# Labels para classificação
productive_labels = ["solicitação de suporte", "dúvida profissional", "tarefa de trabalho"]
unproductive_labels = ["agradecimento", "mensagem festiva", "conversa casual"]

def preprocess_text(text):
    """Pré-processa o texto: tokeniza, remove stop words e pontuação."""
    stop_words = set(stopwords.words('english'))  # Ajuste para 'english' se necessário
    tokens = word_tokenize(text.lower())
    tokens = [word for word in tokens if word not in stop_words and word not in string.punctuation]
    return ' '.join(tokens)

def extract_text_from_file(file):
    """Extrai texto de TXT ou PDF."""
    if file.filename.endswith('.txt'):
        return file.read().decode('utf-8')
    elif file.filename.endswith('.pdf'):
        pdf_reader = PyPDF2.PdfReader(io.BytesIO(file.read()))
        text = ''
        for page in pdf_reader.pages:
            text += page.extract_text() + '\n'
        return text
    else:
        raise ValueError("Apenas arquivos .txt ou .pdf são suportados.")

def classify_email(text):
    """Classifica o email como Produtivo ou Improdutivo."""
    processed_text = preprocess_text(text)
    result = classifier(processed_text, candidate_labels=productive_labels + unproductive_labels)
    top_label = result['labels'][0]
    if top_label in productive_labels:
        return "Produtivo", result['scores'][0]
    else:
        return "Improdutivo", result['scores'][0]

def generate_response(category, text_summary):
    """Gera uma resposta automática simples baseada na categoria."""
    if category == "Produtivo":
        prompt = f"responder profissionalmente: {text_summary[:100]}"
    else:
        prompt = f"responder educadamente: {text_summary[:100]}"
    
    inputs = generator_tokenizer.encode(prompt, return_tensors="pt", max_length=512, truncation=True)
    outputs = generator_model.generate(inputs, max_length=100, num_return_sequences=1, temperature=0.7)
    response = generator_tokenizer.decode(outputs[0], skip_special_tokens=True)
    return response.strip()

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        text = ""
        if 'email_text' in request.form and request.form['email_text']:
            text = request.form['email_text']
        elif 'file' in request.files:
            file = request.files['file']
            if file.filename:
                text = extract_text_from_file(file)

        if text.strip():
            category, confidence = classify_email(text)
            summary = preprocess_text(text)[:200] + "..."  # Resumo curto para o prompt
            suggested_response = generate_response(category, summary)
            
            return render_template(
                'index.html',
                text=text,
                category=category,
                confidence=confidence,  # agora passa float, não string
                response=suggested_response
            )
        else:
            return render_template('index.html', error="Por favor, insira um texto ou envie um arquivo.")

    return render_template('index.html')

if __name__ == '__main__':
    app.run(debug=True)
