# Deploying CodeTrust

Two things can be published: the **dashboard and "Try it" demo** (Streamlit Community Cloud, free, no
sign-up needed by visitors) and the **VS Code extension**. The dashboard is ready to deploy. The
only steps that need *your* login are marked **(you)**.

Nothing here needs an API key. The Groq key is used only to generate code on your own computer. Do
not add it to the host's "Secrets" box, to the repo or to chat.

## 1. The dashboard and demo

What visitors get: the results (per model, per weakness type, wording effects, task drill-down,
scanner agreement) and a **Try it** tab. In **Try it** they pick one of 100 examples (each task's
flawed and safe solution) or paste Python, and see which of the project's 14 Semgrep rules fire. The
code is only scanned, never run. The built-in examples are answered instantly from saved findings
(`results/example_scans.json`); pasted code is scanned live, which takes several seconds.

Files the host uses (already in the repo): `dashboard/app.py` (the app), `dashboard/requirements.txt`
(its packages, including Semgrep; a requirements file next to the app is used before the root one),
`.streamlit/config.toml` (no usage tracking), and the results in `results/` and `data/`.

Steps:

1. **(you)** Open <https://share.streamlit.io> and sign in with GitHub, using the account that owns
   `Nathaniel47/codetrust`. Allow it to read that repository when asked.
2. Choose **Create app**, then deploy a public app from GitHub.
3. Fill in: Repository `Nathaniel47/codetrust`, Branch `main`, Main file path `dashboard/app.py`.
4. Open **Advanced settings** and pick **Python 3.11** (the version this project is built and tested
   on). Leave Secrets empty.
5. Press **Deploy**. The first build installs the packages, Semgrep included, and takes a few
   minutes. Later page loads are quick; a free app that has had no visitors for a while goes to sleep
   and takes a short time to wake when the next person opens it.
6. Optional: in the app's settings, change the web address to something readable such as
   `codetrust`. Put the final link in the README (Step 8).

Check it from a private browser window (no sign-in should be asked):

- The **Per model** tab shows the `groq` and `groq+reminder` bars.
- **Try it** opens with a flawed SQL example and shows one finding; choosing a "(safe)" example
  shows "No rule fired".
- **Task drill-down** shows a prompt and the hand-written solutions, and says the model's own code
  is not published here.

If the build log shows the Semgrep install failing, delete the `semgrep` line from
`dashboard/requirements.txt`, push, and redeploy. The dashboard still works and the Try it tab says
live scanning is switched off.

I tested these requirements in a clean Linux container with Python 3.11 before writing this guide
(see LEARNING.md for the result). I have not been able to test Streamlit's own hosting without your
login.

### Refreshing the results

If you change the rules or the tasks, rebuild the saved example findings first (needs Docker):

```powershell
python -m codetrust.scan.live
```

Regenerate and score on your own computer (see README), then commit `results/` and push. The host
redeploys by itself.

## 2. The VS Code extension

A built package is at `build/codetrust-0.1.0.vsix` (git-ignored; rebuild with the commands below).

```powershell
cd extension
npm install
npm test
npx @vscode/vsce package --no-dependencies
```

Install it on your own computer without publishing anything:

```powershell
code --install-extension ..\build\codetrust-0.1.0.vsix
```

Publishing it so others can search for it needs your own accounts:

- **VS Code Marketplace (you).** Create a publisher at <https://marketplace.visualstudio.com/manage>
  (a Microsoft account; an Azure DevOps personal access token with the Marketplace "Manage"
  permission). Change `"publisher": "codetrust-dev"` in `extension/package.json` to your publisher
  ID (that value is a placeholder), then `npx @vscode/vsce login <publisher>` and
  `npx @vscode/vsce publish --no-dependencies`. Type the token only into that prompt.
- **Open VSX (you), no Microsoft account.** Sign in at <https://open-vsx.org> with GitHub, accept
  its publisher agreement, create a token, then `npx ovsx publish ..\build\codetrust-0.1.0.vsix -p
  <token>`.

The optional "use local Semgrep" setting is off by default and is machine-scoped, so a workspace
cannot switch it on. Mention that in the listing.

## 3. Decisions to make before announcing

- **Raw model answers.** They are not in the repository. The dashboard shows the prompt and this
  project's own solutions instead, and the repo ships scores, prompts, tasks and rules. Groq's terms
  give you the rights to the output and OpenAI's licence for the model is Apache-2.0, but generated
  code may carry other people's licences, so publishing the 1,200 answers is your call.
- **Licences.** Code is MIT and the dataset is CC BY 4.0 (credit Nathaniel Ankomah Aidoo); both
  are in `LICENSE` and the README.
