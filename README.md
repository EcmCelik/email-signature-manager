# Email Signature Manager

A Python/Tkinter desktop utility that creates consistent, customizable email signatures and exports files for classic Outlook. It addresses a common business need: replacing manual signature formatting with a repeatable, user-driven workflow.

## Features

- Create signatures with employee details, company name, optional secondary title, social links, tagline and logo.
- Open a local browser preview before exporting.
- Export HTML, plain-text and RTF versions, with local image assets when supplied.
- Install signatures into the current user's classic Outlook signature folder on Windows.
- Preserve existing signatures by generating unique filenames.
- Support international characters in text and RTF output.
- No network service, database or third-party runtime dependencies.

## Example signature

Open [the sample HTML signature](examples/sample-signature.htm) in a browser for a fictional example. The screenshot and Windows Outlook verification can be added after local testing.

## Technologies

Python · Tkinter · HTML · CSS (table layout with inline styles) · PyInstaller

## Getting started

**Requirements:** Python 3.10 or newer with Tkinter. Preview and export work on desktop platforms with Tkinter; direct installation requires Windows and classic Outlook.

Clone this repository after creating it, or extract a downloaded ZIP. Open a terminal in the project directory:

```bash
python app.py
```

On Linux, if Tkinter is missing, install your distribution's Tkinter package (for example, `python3-tk` on Debian/Ubuntu).

1. Fill in the required name and job title fields and any optional information.
2. Choose a company logo if desired (PNG, JPEG or GIF, maximum 5 MB).
3. Select **Preview** to open the generated HTML locally.
4. Select **Export files** to save the HTML, TXT, RTF and any image asset folder.
5. On Windows with classic Outlook, close Outlook and select **Install in Outlook**. Restart Outlook and select the newly created signature where supported by your local Outlook configuration.

The optional picture-embedding setting is clearly prompted before any registry edit. It affects only the current user's Office 16.0 Outlook setting. The application does not select a default signature automatically, and does not support new Outlook, Outlook on the web or cloud-roaming signatures.

## Project structure

```text
app.py                    Tkinter interface
signature_generator.py    Model, HTML/RTF generation and export
outlook_installer.py      Windows classic Outlook integration
templates/signature.html  Email template
example.py                Fictional example generator
examples/                 Generated fictional example
tests/                    Standard-library unit tests
requirements-build.txt    Optional Windows executable build dependency
```

## Testing

```bash
python -m unittest discover -s tests -v
python example.py
```

The automated tests cover input validation, HTML escaping, URL handling, Unicode RTF, filename safety, image copying, export and the installer with a mocked destination. Windows Outlook installation and the desktop UI still require manual testing.

## Build a Windows executable (optional)

Run on Windows from the project directory:

```powershell
python -m pip install -r requirements-build.txt
python -m PyInstaller --noconfirm --onefile --windowed --name Email-Signature-Manager --add-data "templates;templates" app.py
```

The executable is created in `dist/`. Build output is excluded from source control.

## Privacy and usage

The application stores generated files locally. Browser previews use temporary folders that can contain personal information; delete them when no longer needed. Keep exported real employee signatures and corporate logos out of the repository. This repository contains only fictional example data.

This project is prepared as a portfolio demonstration. Verify permission to publish or redistribute the source code before making the repository public.
