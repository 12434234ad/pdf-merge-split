from flask import Flask, render_template, request, send_file, jsonify
from PyPDF2 import PdfReader, PdfWriter
import os
from werkzeug.utils import secure_filename
import tempfile
import math

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 增加到100MB

# 确保上传目录存在
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() == 'pdf'

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/merge', methods=['POST'])
def merge_pdfs():
    if 'files' not in request.files:
        return '没有选择文件', 400
    
    files = request.files.getlist('files')
    if not files or files[0].filename == '':
        return '没有选择文件', 400

    # 创建临时文件来存储合并后的PDF
    temp_output = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
    merger = PdfWriter()

    try:
        for file in files:
            if file and allowed_file(file.filename):
                # 保存上传的文件
                temp_input = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
                file.save(temp_input.name)
                temp_input.close()

                # 读取PDF并添加到合并器
                reader = PdfReader(temp_input.name)
                for page in reader.pages:
                    merger.add_page(page)
                
                os.unlink(temp_input.name)

        # 写入合并后的PDF
        merger.write(temp_output.name)
        temp_output.close()

        return send_file(
            temp_output.name,
            as_attachment=True,
            download_name='merged.pdf',
            mimetype='application/pdf'
        )

    except Exception as e:
        return f'处理文件时出错: {str(e)}', 500
    finally:
        # 清理临时文件
        if os.path.exists(temp_output.name):
            os.unlink(temp_output.name)

@app.route('/split', methods=['POST'])
def split_pdf():
    if 'file' not in request.files:
        return '没有选择文件', 400
    
    file = request.files['file']
    split_type = request.form.get('split_type', 'page')  # 'page' 或 'count'
    split_value = int(request.form.get('split_value', 1))
    
    if file.filename == '':
        return '没有选择文件', 400

    if not allowed_file(file.filename):
        return '只支持PDF文件', 400

    try:
        # 保存上传的文件
        temp_input = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
        file.save(temp_input.name)
        temp_input.close()

        # 读取PDF
        reader = PdfReader(temp_input.name)
        total_pages = len(reader.pages)

        # 创建临时目录存储分割后的文件
        temp_dir = tempfile.mkdtemp()
        zip_path = os.path.join(temp_dir, 'split_pdfs.zip')

        if split_type == 'page':
            # 按页数分割
            for page_num in range(total_pages):
                writer = PdfWriter()
                writer.add_page(reader.pages[page_num])
                
                output_path = os.path.join(temp_dir, f'page_{page_num + 1}.pdf')
                with open(output_path, 'wb') as output_file:
                    writer.write(output_file)
        else:
            # 按份数分割
            pages_per_file = math.ceil(total_pages / split_value)
            for i in range(split_value):
                writer = PdfWriter()
                start_page = i * pages_per_file
                end_page = min((i + 1) * pages_per_file, total_pages)
                
                for page_num in range(start_page, end_page):
                    writer.add_page(reader.pages[page_num])
                
                output_path = os.path.join(temp_dir, f'part_{i + 1}.pdf')
                with open(output_path, 'wb') as output_file:
                    writer.write(output_file)

        # 创建ZIP文件
        import zipfile
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            for filename in os.listdir(temp_dir):
                if filename.endswith('.pdf'):
                    zipf.write(
                        os.path.join(temp_dir, filename),
                        filename
                    )

        return send_file(
            zip_path,
            as_attachment=True,
            download_name='split_pdfs.zip',
            mimetype='application/zip'
        )

    except Exception as e:
        return f'处理文件时出错: {str(e)}', 500
    finally:
        # 清理临时文件
        if os.path.exists(temp_input.name):
            os.unlink(temp_input.name)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000) 