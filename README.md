# FQCloudPorter  
**Batch FASTQ Uploader to Google Cloud Platform (GCP)**  

FQCloudPorter is a lightweight **desktop GUI tool** built with **Python & Tkinter** that allows labs to upload large FASTQ datasets to Google Cloud Storage buckets. It provides real-time upload monitoring with:  

- File-by-file status tracking ✅  
- Transfer speed and ETA display ⏱️  
- Upload progress bar 📊  
- Cancel & refresh options 🔄  
- Auto logging for each batch upload 📝  

This tool helps labs securely and easily transfer large genomics data to the cloud with minimal technical overhead.  

---

## 📂 Features
- Select any folder containing FASTQ (or other files).  
- Automatically calculates number of files and total size before upload.  
- Uploads to the specified destination folder in your Google Cloud bucket.  
- Displays real-time **transfer speed, elapsed time, ETA, % completion**.  
- Supports **cancel** and **refresh** functionality.  
- Generates a local log file: `Batch_upload_log.txt`.  
- Can be packaged into a **standalone desktop application (EXE)**.  

---

## ⚙️ Requirements

Before using this tool, ensure the following are installed and configured:

1. **Python (3.8 or higher)**  
   👉 [Download Python](https://www.python.org/downloads/)  

2. **Google Cloud SDK** (for `gsutil`)  
   - Install from: [Google Cloud SDK Install Guide](https://cloud.google.com/sdk/docs/install)  
   - After installation, authenticate:  
     ```bash
     gcloud auth login
     gcloud auth application-default login
     ```
   - Verify `gsutil` works from your terminal:  
     ```bash
     gsutil ls
     ```

3. **Python dependencies** (install via `pip`):  
   ```bash
   pip install -r requirements.txt
   ```

## 📦 Requirements File (`requirements.txt`)

```txt
tk
```
(The script primarily uses Python standard libraries; Tkinter is bundled with Python on most platforms.)

🚀 How to Run
Clone this repository or download the script:

```bash
git clone https://github.com/prabirsh/FQCloudPorter.git
cd FQCloudPorter
```
Update the script with your gsutil path and bucket name:

```python
GSUTIL_PATH = r"Path of gsutil"     # Example: C:\\Users\\DELL\\AppData\\Local\\Google\\Cloud SDK\\google-cloud-sdk\\bin\\gsutil.cmd
BUCKET_NAME = "gs://your-bucket-name"
```
Run the application:
```bash
python gcs_uploader_v2.py
```
Select your folder and click Upload to start transferring files to Google Cloud.

💻 Build Desktop Application (Optional)
You can package this script into a standalone desktop app (.exe) using PyInstaller:

Install PyInstaller:

```bash
pip install pyinstaller
```
Build executable:

```bash
python -m PyInstaller --onefile --noconsole gcs_uploader_v2.py
```
The compiled executable will be available in the dist/ folder.

📝 Logging
Each upload creates/updates a file: Batch_upload_log.txt inside the source folder.

Logs include timestamps, gsutil output, and file-wise upload status.

📧 Support
If you face issues during data upload, please contact:
📩 prabir@4basecare.com
