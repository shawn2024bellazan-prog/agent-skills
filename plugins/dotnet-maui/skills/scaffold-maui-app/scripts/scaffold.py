#!/usr/bin/env python3
"""Scaffold a .NET MAUI or Blazor working directory.

Progressive levels:
  Stubs only:  python scripts/scaffold.py --name MyApp
  MAUI:        python scripts/scaffold.py --name MyApp --dotnet
  Blazor:      python scripts/scaffold.py --name MyApp --blazor
  Examples:    python scripts/scaffold.py --list-examples
  References:  python scripts/scaffold.py --show-references
  Template:    python scripts/scaffold.py --template --name MyApp

--dry-run previews without writing.  Existing dirs are not overwritten
without --force.  Exit codes: 0 ok, 1 dotnet error, 2 invalid input, 3 exists.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

KIND = "dotnet-maui app"
SUBDIR = "dotnet-maui"
LAYOUT = "folder"
EXT = ""
ENTRY = "App.razor"
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]*(?:[._-][A-Za-z0-9]+)*$")
EXAMPLES = Path(__file__).resolve().parent.parent / "assets" / "examples"
REFERENCES = Path(__file__).resolve().parent.parent / "references"
TEMPLATES = Path(__file__).resolve().parent.parent / "assets" / "templates"

STUB_FILES = {
    "App.razor": (
        "<Router AppAssembly=\"@typeof(App).Assembly\">\n"
        "    <Found Context=\"routeData\">\n"
        "        <RouteView RouteData=\"@routeData\" DefaultLayout=\"@typeof(MainLayout)\" />\n"
        "    </Found>\n"
        "    <NotFound>\n"
        "        <PageTitle>Not found</PageTitle>\n"
        "        <LayoutView Layout=\"@typeof(MainLayout)\">\n"
        "            <p>Sorry, nothing was found at this address.</p>\n"
        "        </LayoutView>\n"
        "    </NotFound>\n"
        "</Router>\n"
    ),
    "MainLayout.razor": (
        "@inherits LayoutComponentBase\n\n"
        "<div class=\"page\">\n"
        "    <main>\n"
        "        <article class=\"content px-4\">\n"
        "            @Body\n"
        "        </article>\n"
        "    </main>\n"
        "</div>\n"
    ),
    "Pages/Index.razor": (
        "@page \"/\"\n\n"
        "<PageTitle>{name}</PageTitle>\n\n"
        "<h1>Hello from {name}!</h1>\n\n"
        "<p>Welcome to your new app.</p>\n"
    ),
}


def fail(msg, code=2):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def list_examples():
    return sorted(p.relative_to(EXAMPLES).as_posix()
                  for p in EXAMPLES.rglob("*") if p.is_file()) if EXAMPLES.is_dir() else []


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", help="PascalCase app name, e.g. MyWeatherApp")
    ap.add_argument("--dotnet", action="store_true",
                    help="run `dotnet new maui` instead of writing stubs")
    ap.add_argument("--blazor", action="store_true",
                    help="run `dotnet new blazorserver` instead of writing stubs")
    ap.add_argument("--example", help="write a bundled example verbatim")
    ap.add_argument("--list-examples", action="store_true",
                    help="list bundled examples and exit")
    ap.add_argument("--show-references", action="store_true",
                    help="list the mirrored references/ tree and exit (progressive disclosure)")
    ap.add_argument("--template", action="store_true",
                    help="copy a customisable template from assets/templates/ (use with --name)")
    ap.add_argument("--scope", choices=["project", "global"], default="project")
    ap.add_argument("--root", help="explicit .agents directory; overrides --scope")
    ap.add_argument("--force", action="store_true", help="overwrite existing files")
    ap.add_argument("--dry-run", action="store_true", help="print targets, write nothing")
    args = ap.parse_args()

    if args.list_examples:
        found = list_examples()
        print("\n".join(found) if found else "(no bundled examples)")
        return

    if args.show_references:
        if REFERENCES.is_dir():
            files = sorted(p.relative_to(REFERENCES).as_posix()
                           for p in REFERENCES.rglob("*") if p.is_file())
            print("\n".join(files) if files else "(no reference files)")
        else:
            print("(no references/ directory)")
        return

    base = Path(args.root).expanduser() if args.root else (
        Path.home() / ".agents" if args.scope == "global" else Path.cwd() / ".agents")
    base_r = base.resolve()

    if args.template:
        if not TEMPLATES.is_dir():
            fail("no assets/templates/ directory in this plugin")
        tmpl_files = sorted(p for p in TEMPLATES.rglob("*") if p.is_file())
        if not tmpl_files:
            fail("no template files found in assets/templates/")
        chosen = tmpl_files[0]
        if args.name:
            candidates = [f for f in tmpl_files if args.name.lower() in f.stem.lower()]
            if candidates:
                chosen = candidates[0]
        content = chosen.read_text(encoding="utf-8")
        if args.name:
            content = content.replace("@@NAME@@", args.name)
        target = base / SUBDIR / (args.name or "MyApp") / chosen.name
        if base_r not in target.resolve().parents:
            fail("resolved target escapes the .agents directory")
        if args.dry_run:
            print(f"[dry-run] would write {target}\n---\n{content}\n")
            return
        if target.exists() and not args.force:
            fail(f"{target} already exists (use --force to overwrite)", 3)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        print(f"wrote {target}")
        return

    if args.example:
        rel = Path(args.example)
        src = (EXAMPLES / rel).resolve()
        if EXAMPLES.resolve() not in src.parents and src != EXAMPLES.resolve():
            fail("example path escapes the examples directory")
        if not src.exists():
            fail(f"unknown example '{args.example}'. Available: {', '.join(list_examples()) or 'none'}")
        files = [src] if src.is_file() else sorted(p for p in src.rglob("*") if p.is_file())
        for f in files:
            target = base / SUBDIR / f.relative_to(EXAMPLES)
            if base_r not in target.resolve().parents:
                fail("resolved target escapes the .agents directory")
            if args.dry_run:
                print(f"[dry-run] would write {target}")
            else:
                if target.exists() and not args.force:
                    fail(f"{target} already exists (use --force to overwrite)", 3)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
                print(f"wrote {target}")
        return

    # Blank / dotnet / blazor mode
    if not args.name:
        fail("--name is required (or use --example / --list-examples / --show-references / --template)")
    if not NAME_RE.match(args.name):
        fail("--name must start with a letter and contain only letters, digits, dots, hyphens or underscores")

    app_dir = base / SUBDIR / args.name

    if args.dotnet or args.blazor:
        template = "maui" if args.dotnet else "blazorserver"
        cmd = ["dotnet", "new", template, "-n", args.name, "-o", str(app_dir)]
        if args.dry_run:
            print(f"[dry-run] would run: {' '.join(cmd)}")
            return
        if app_dir.exists() and not args.force:
            fail(f"{app_dir} already exists (use --force to overwrite)", 3)
        app_dir.mkdir(parents=True, exist_ok=True)
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(result.stdout)
            print(result.stderr, file=sys.stderr)
            sys.exit(1)
        print(result.stdout.strip())
        print(f"created {app_dir}")
    else:
        # Stub level: Razor page stubs, no dotnet required
        if app_dir.exists() and not args.force:
            fail(f"{app_dir} already exists (use --force to overwrite)", 3)
        for rel, content in STUB_FILES.items():
            target = app_dir / rel
            if args.dry_run:
                print(f"[dry-run] would write {target}")
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content.format(name=args.name), encoding="utf-8")
                print(f"wrote {target}")


if __name__ == "__main__":
    main()
