from flask import Flask, render_template_string, request, redirect, url_for, session, send_from_directory, jsonify
import os
import uuid

app = Flask(__name__)
app.secret_key = "supersecretkey"  # Required for sessions
UPLOAD_FOLDER = "uploads"
ADMIN_PASSWORD = "Admin2411"

# Ensure uploads folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Store video data in memory
videos = {}  # {video_id: filename}

# Templates
login_template = """
<!DOCTYPE html>
<html>
<head>
  <title>Admin Login</title>
  <style>
    body { font-family: Arial; text-align: center; margin-top: 50px; }
    input, button { padding: 10px; margin: 10px; width: 250px; }
    button { background: #4CAF50; color: white; border: none; cursor: pointer; }
  </style>
</head>
<body>
  <h2>Admin Login</h2>
  <form method="POST">
    <input type="password" name="password" placeholder="Enter Admin Password" required><br>
    <button type="submit">Login</button>
  </form>
</body>
</html>
"""

admin_template = """
<!DOCTYPE html>
<html>
<head>
  <title>Admin Panel</title>
  <style>
    body { font-family: Arial; padding: 20px; background: #f7f7f7; }
    h1 { color: #333; }
    .upload-box, .video-list { background: white; padding: 20px; margin: 20px 0; border-radius: 8px; box-shadow: 0 2px 6px rgba(0,0,0,0.2); }
    input, button { padding: 10px; margin: 10px 0; width: 100%; }
    button { background: #4CAF50; color: white; border: none; cursor: pointer; }
    ul { list-style-type: none; padding: 0; }
    li { margin: 10px 0; padding: 10px; background: #eee; border-radius: 5px; }
    a { margin-right: 10px; text-decoration: none; color: blue; }
  </style>
</head>
<body>
  <h1>Admin Panel</h1>
  <div class="upload-box">
    <h3>Upload Video</h3>
    <form action="/upload" method="POST" enctype="multipart/form-data">
      <input type="file" name="video" accept="video/*" required><br>
      <button type="submit">Upload</button>
    </form>
  </div>

  <div class="video-list">
    <h3>Uploaded Videos</h3>
    <ul>
      {% for id, file in videos.items() %}
        <li>
          {{ file }}
          <a href="/video/{{ id }}" target="_blank">▶ Play</a>
          <a href="/download/{{ id }}">⬇ Download</a>
          <input type="text" value="{{ request.host_url }}video/{{ id }}" readonly style="width:70%;" onclick="this.select();">
        </li>
      {% endfor %}
    </ul>
  </div>
</body>
</html>
"""

video_template = """
<!DOCTYPE html>
<html>
<head>
  <title>Video Player</title>
  <style>
    body { text-align: center; font-family: Arial; margin-top: 50px; }
    video { width: 90%; max-width: 600px; border: 2px solid #333; border-radius: 10px; }
    button { margin-top: 20px; padding: 10px; background: #4CAF50; color: white; border: none; cursor: pointer; }
  </style>
</head>
<body>
  <h2>Video Player</h2>
  <video id="videoPlayer" controls></video><br>
  <a id="downloadBtn"><button>⬇ Download</button></a>

  <script>
    const id = window.location.pathname.split("/").pop();
    fetch(`/api/video/${id}`)
      .then(res => res.json())
      .then(data => {
        document.getElementById('videoPlayer').src = data.url;
        document.getElementById('downloadBtn').href = `/download/${id}`;
      })
      .catch(() => {
        document.body.innerHTML = "<h2>Video not found</h2>";
      });
  </script>
</body>
</html>
"""

@app.route("/")
def home():
    return "<h2>Welcome to Video Share</h2><p>Go to <a href='/admin'>/admin</a> to login as admin.</p>"

@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["admin_logged_in"] = True
            return redirect(url_for("admin_panel"))
        else:
            return "<h3>❌ Incorrect Password!</h3><a href='/admin'>Try Again</a>"
    if session.get("admin_logged_in"):
        return redirect(url_for("admin_panel"))
    return render_template_string(login_template)

@app.route("/panel")
def admin_panel():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))
    return render_template_string(admin_template, videos=videos, request=request)

@app.route("/upload", methods=["POST"])
def upload_video():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    video = request.files.get("video")
    if not video:
        return "<h3>No file uploaded!</h3><a href='/panel'>Go Back</a>"

    ext = os.path.splitext(video.filename)[1]
    video_id = str(uuid.uuid4())
    filename = f"{video_id}{ext}"
    video.save(os.path.join(UPLOAD_FOLDER, filename))
    videos[video_id] = filename

    return redirect(url_for("admin_panel"))

@app.route("/video/<video_id>")
def video_page(video_id):
    if video_id not in videos:
        return "<h3>❌ Video not found!</h3>"
    return render_template_string(video_template)

@app.route("/api/video/<video_id>")
def get_video(video_id):
    if video_id not in videos:
        return jsonify({"error": "Video not found"}), 404
    return jsonify({
        "url": f"/uploads/{videos[video_id]}",
        "name": videos[video_id]
    })

@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route("/download/<video_id>")
def download_video(video_id):
    if video_id not in videos:
        return "<h3>❌ Video not found!</h3>"
    filename = videos[video_id]
    return send_from_directory(UPLOAD_FOLDER, filename, as_attachment=True)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=3000)