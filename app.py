from io import BytesIO
from flask import Flask, render_template, request, send_file, jsonify
from PyPDF2 import PdfMerger

app = Flask(__name__)

@app.get("/")
def index():
    return render_template("index.html")

@app.post("/merge")
def merge_pdfs():
    """
    Expected multipart/form-data:
      - files[]: multiple PDF files
      - order: comma-separated list of filenames in the desired order
    """
    uploaded_files = request.files.getlist("files[]")
    if not uploaded_files:
        return jsonify({"error": "No files were uploaded."}), 400

    order = request.form.get("order", "").strip()
    if not order:
        return jsonify({"error": "Missing 'order' parameter."}), 400

    desired_order_names = [name for name in order.split(",") if name]
    uploaded_by_name = {f.filename: f for f in uploaded_files}

    # Validate all ordered names exist
    missing = [name for name in desired_order_names if name not in uploaded_by_name]
    if missing:
        return jsonify({"error": f"Ordered file(s) not found in upload: {missing}"}), 400

    merger = PdfMerger()
    try:
        for name in desired_order_names:
            file_storage = uploaded_by_name[name]
            # Important: rewind stream and append
            file_storage.stream.seek(0)
            merger.append(file_storage.stream)

        output = BytesIO()
        merger.write(output)
        merger.close()
        output.seek(0)

        return send_file(
            output,
            mimetype="application/pdf",
            as_attachment=True,
            download_name="merged.pdf",
        )
    except Exception as exc:
        try:
            merger.close()
        except Exception:
            pass
        return jsonify({"error": f"Failed to merge PDFs: {str(exc)}"}), 500

if __name__ == "__main__":
    # For development only. In production, run with gunicorn/uwsgi.
    app.run(host="0.0.0.0", port=5000, debug=True)
