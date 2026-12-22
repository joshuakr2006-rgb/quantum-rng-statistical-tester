# Joshua's final submission checklist

**Personal deadline:** 22 December 2026, 11:59 PM IST  
**Official deadline:** 25 December 2026, 11:59 PM IST

1. Extract the ZIP, open the inner folder in VS Code and follow README.md's Windows steps.
2. Run the unit tests and main program yourself. Check your own console and images. If an error occurs, copy its full message and share it.
3. Capture your own terminal test results and output table if your evaluator requires screenshots. Generated plots and genuine logs from the verification run are included.
4. Review the separate 12-section presentation, verify your name and that you can explain the results. If you rerun with different settings, update figures in the PPT to match your own run.
5. Create a new public GitHub repository, suggested name: quantum-rng-statistical-tester. Upload this project's source and outputs, excluding .venv, caches, API keys, credentials, and any private personal files. The supplied .gitignore helps.
6. Verify the repository is publicly accessible by opening the GitHub repository URL in an Incognito/InPrivate browser.
7. Download the presentation as PowerPoint (.pptx), then attach it and the repository URL to the official Google Form from your internship communication. Check all required fields, attachments and access permissions.
8. Submit and save the confirmation receipt or screenshot.

AI assistance is disclosed in README.md. Do not claim independent work or hardware execution that you did not perform.

## Git commands (PowerShell)
Create an EMPTY repo on GitHub (public, no pre-created README/license/gitignore), then in the project folder:

```powershell
git init
git branch -M main
git add .
git status --short
git commit -m "Complete QRNG simulation and statistical validation"
git remote add origin https://github.com/YOUR_USERNAME/quantum-rng-statistical-tester.git
git push -u origin main
```

Replace YOUR_USERNAME with your actual GitHub username. For a new machine, Git may prompt you to sign in.
