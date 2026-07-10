# GitHub setup (manual steps)

Per `CLAUDE.md` §5, Claude Code never creates or pushes a remote repository without
explicit user authorization and credentials. This document is the manual procedure for
connecting this local repository to GitHub when you're ready.

## 1. Create the GitHub repository

Create an empty repository on GitHub (no README, no `.gitignore`, no license — this repo
already has all three). For example, via the GitHub CLI:

```bash
gh repo create <your-username>/meridian --private --source=. --remote=origin
```

Or manually via github.com, then continue below.

## 2. Add the remote and push

```bash
git remote add origin git@github.com:<your-username>/meridian.git
# or, using HTTPS:
# git remote add origin https://github.com/<your-username>/meridian.git

git push -u origin main
git push origin --tags   # pushes phase checkpoint tags, e.g. phase-0-complete
```

## 3. Verify CI runs

After the first push, check the "Actions" tab on GitHub to confirm `.github/workflows/ci.yml`
runs and passes on `main`. Every subsequent push and pull request triggers it automatically.

## 4. Branch protection (optional, recommended once collaborating)

Under Settings → Branches, consider requiring the CI workflow to pass before merging to
`main`.

## Notes

- Repository visibility (public/private) is your choice; nothing in this project requires
  a public repository.
- No secrets are stored in this repository. If you later add GitHub Actions secrets (e.g.
  for a deployment step), configure them under Settings → Secrets and variables → Actions —
  never commit them to `.env` or any tracked file.
