from flask import Flask, render_template, request, send_from_directory
import os
import pandas as pd

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB

# Ensure the folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

ALLOWED_EXTENSIONS = {'csv', 'xlsx'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# To Open Webpage
@app.route('/<path:filename>')
def serve_page(filename):
    return send_from_directory('templates', filename)



@app.route('/')
def index():
    return render_template('upload.html', table_html=None)

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return "No file part"
    
    file = request.files['file']

    if file.filename == '':
        return "No file selected"

    if file and allowed_file(file.filename):
    # Filename
        if file.filename.endswith('.csv'):
            save_name = 'analysis.csv'
        else:
            save_name = 'analysis.xlsx'
            
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(filepath)  

        if file.filename.endswith('.csv'):
            df = pd.read_csv(filepath)
        else:
            df = pd.read_excel(filepath)

        # Save dashboard
        df.to_excel(os.path.join(app.config['UPLOAD_FOLDER'], 'processed_dashboard.xlsx'), index=False)

        # Preview table
        table_html = df.head(50).to_html(classes='table table-striped', border=0)

        return render_template('upload.html', table_html=table_html, filename=file.filename)

    return "File type not allowed"

@app.route('/download')
def download_file():
    return send_from_directory(app.config['UPLOAD_FOLDER'], 'processed_dashboard.xlsx', as_attachment=True)


if __name__ == '__main__':
    app.run(debug=True)
