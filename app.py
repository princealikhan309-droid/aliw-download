from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import yt_dlp
import os
import uuid

app = Flask(__name__)
CORS(app)
DOWNLOAD_FOLDER = "downloads"
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

HTML = """
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Aliw Download</title>
<style>
*{margin:0;padding:0;box-sizing:border-box;font-family:Arial}
body{background:#0a0a0f;color:#fff;min-height:100vh;display:flex;align-items:center;justify-content:center;padding:20px}
.container{width:100%;max-width:520px}
.logo{text-align:center;margin-bottom:20px}
.logo h1{font-size:34px;font-weight:800}
.logo h1 span{color:#ff0050}
.logo p{color:#aaa;font-size:13px;margin-top:6px}
.card{background:#1a1a22;border-radius:24px;padding:24px}
input{width:100%;padding:14px;border-radius:14px;border:1px solid #333;background:#0f0f15;color:#fff;outline:none}
.btn-main{width:100%;padding:14px;border:none;border-radius:14px;background:#ff0050;color:#fff;font-weight:700;font-size:16px;cursor:pointer;margin-top:14px}
.result{margin-top:18px;display:none}
.result img{width:100%;border-radius:16px}
.row{display:flex;gap:10px;margin-top:10px}
select{flex:1;padding:12px;border-radius:12px;background:#0f0f15;color:#fff;border:1px solid #333}
.btn-dl{flex:1.5;padding:12px;border:none;border-radius:12px;background:#00c853;color:#fff;font-weight:700;cursor:pointer}
</style>
</head>
<body>
<div class="container">
<div class="logo"><h1>Aliw <span>Download</span></h1><p>TikTok & Facebook - HD Quality</p></div>
<div class="card">
<input id="link" placeholder="Yahan Reels link paste karo...">
<button class="btn-main" onclick="getInfo()">GET VIDEO</button>
<div id="result" class="result"></div>
</div>
</div>
<script>
async function getInfo(){
 let url=document.getElementById('link').value;
 if(!url) return alert('Pehle link paste karo');
 document.getElementById('result').innerHTML='Loading...';
 document.getElementById('result').style.display='block';
 let res=await fetch('/api/info',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url})});
 let data=await res.json();
 if(data.error) return alert(data.error);
 let options=data.formats.map(f=>`<option value="${f.height}">${f.height}p HD</option>`).join('');
 document.getElementById('result').innerHTML=`<img src="${data.thumbnail}"><p>${data.title||''}</p><div class="row"><select id="quality">${options}</select><button class="btn-dl" onclick="downloadVideo()">Download</button></div>`;
}
async function downloadVideo(){
 let url=document.getElementById('link').value;
 let height=document.getElementById('quality').value;
 let res=await fetch('/api/download',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url,height})});
 let blob=await res.blob();
 let a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='video.mp4';a.click();
}
</script>
</body>
</html>
"""

@app.route('/')
def home(): return HTML

@app.route('/api/info', methods=['POST'])
def get_info():
    url = request.get_json().get('url')
    ydl_opts = {'quiet': True, 'no_warnings': True, 'skip_download': True}
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            formats, seen = [], set()
            for f in info.get('formats', []):
                h = f.get('height')
                if h and h not in seen and f.get('vcodec') != 'none':
                    seen.add(h); formats.append({'height': h})
            formats = sorted(formats, key=lambda x: x['height'], reverse=True)
            return jsonify({'title': info.get('title'), 'thumbnail': info.get('thumbnail'), 'formats': formats})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/download', methods=['POST'])
def download_video():
    data = request.get_json()
    url, height = data.get('url'), data.get('height', '720')
    filename = f"{uuid.uuid4()}.mp4"
    filepath = os.path.join(DOWNLOAD_FOLDER, filename)
    ydl_opts = {'format': f'best[height<={height}]/best', 'outtmpl': filepath, 'quiet': True, 'merge_output_format': 'mp4'}
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        return send_file(filepath, as_attachment=True, download_name='video.mp4')
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(port=5000, debug=True)
    