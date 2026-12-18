"""Public video hosting through a GitHub Release asset (free). Needs the gh CLI and GITHUB_TOKEN (provided in Actions)."""
import subprocess

def upload(video_path, tag, repo):
    subprocess.run(["gh", "release", "create", tag, video_path, "--repo", repo, "--title", tag, "--notes", "FLUNE DEALS episode video"], check=True)
    name = video_path.split("/")[-1]
    return f"https://github.com/{repo}/releases/download/{tag}/{name}"
