# Deployment Guide: Streamlit Dashboard

Follow these steps to deploy your dashboard to Streamlit Community Cloud and get a shareable link for your resume.

## Step 1: Initialize Git Repository

```bash
# Navigate to your project directory
cd /Users/vinaymajjiga/Desktop/aimlproj

# Initialize git repository
git init

# Add all files
git add .

# Create initial commit
git commit -m "Initial commit: Houston Climate Risk Dashboard"
```

## Step 2: Create GitHub Repository

1. Go to [GitHub.com](https://github.com) and sign in
2. Click the **"+"** icon in the top right → **"New repository"**
3. Repository name: `houston-climate-risk-dashboard` (or your preferred name)
4. Description: "Interactive Streamlit dashboard for analyzing climate risk across Greater Houston census tracts"
5. Choose **Public** (required for free Streamlit Community Cloud)
6. **DO NOT** initialize with README, .gitignore, or license (we already have these)
7. Click **"Create repository"**

## Step 3: Push to GitHub

GitHub will show you commands. Use these (replace `YOUR_USERNAME` with your GitHub username):

```bash
# Add GitHub remote (replace YOUR_USERNAME with your actual GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/houston-climate-risk-dashboard.git

# Rename branch to main (if needed)
git branch -M main

# Push to GitHub
git push -u origin main
```

## Step 4: Deploy to Streamlit Community Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io)
2. Click **"Sign in"** → Sign in with your **GitHub account**
3. Click **"New app"**
4. Fill in the form:
   - **Repository**: Select your repository (`houston-climate-risk-dashboard`)
   - **Branch**: `main`
   - **Main file path**: `app/dashboard.py`
   - **App URL**: Choose a custom URL (e.g., `houston-climate-risk`)
5. Click **"Deploy!"**

## Step 5: Wait for Deployment

- Streamlit will install dependencies from `requirements.txt`
- First deployment takes 2-5 minutes
- You'll see build logs in real-time
- Once complete, you'll get a URL like: `https://houston-climate-risk.streamlit.app`

## Step 6: Update Your Resume

Add the link to your resume:
- **Portfolio/Projects section**: "Houston Climate Risk Dashboard - [Your Streamlit URL]"
- Or create a dedicated "Live Projects" section

## Troubleshooting

### If deployment fails:

1. **Check requirements.txt**: Make sure all dependencies are listed
2. **Check file paths**: Ensure data files are in the correct location
3. **Check logs**: Streamlit shows error messages in the deployment logs

### Common Issues:

- **"Module not found"**: Add missing package to `requirements.txt`
- **"File not found"**: Check that data files are committed to GitHub
- **"Port already in use"**: This is normal for Streamlit Cloud, ignore it

## Updating Your App

After making changes:

```bash
# Make your changes to dashboard.py

# Commit changes
git add .
git commit -m "Updated dashboard with new features"

# Push to GitHub
git push

# Streamlit will automatically redeploy (takes 1-2 minutes)
```

## Important Notes

- **Data files**: Make sure your CSV files in `data/processed/` are committed to GitHub (they're needed for the app to run)
- **File size limit**: GitHub has a 100MB file limit. If your data files are too large, consider:
  - Using Git LFS (Large File Storage)
  - Or hosting data files elsewhere and loading via URL
- **Privacy**: Since the repo is public, anyone can see your code and data

## Your Deployment Checklist

- [ ] Git repository initialized
- [ ] All files committed
- [ ] GitHub repository created (public)
- [ ] Code pushed to GitHub
- [ ] Streamlit Community Cloud account created
- [ ] App deployed successfully
- [ ] Tested the live URL
- [ ] Added link to resume

## Quick Reference

**Your Streamlit URL will be**: `https://[your-app-name].streamlit.app`

**GitHub repo**: `https://github.com/YOUR_USERNAME/houston-climate-risk-dashboard`

Good luck with your deployment! 🚀

