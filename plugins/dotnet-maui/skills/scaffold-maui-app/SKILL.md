---
name: scaffold-maui-app
description: Scaffold a .NET MAUI or Blazor working directory. Without --dotnet/--blazor writes Razor page stubs only; with --dotnet runs dotnet new maui; with --blazor runs dotnet new blazorserver.
---

# scaffold-maui-app

Create a `.NET MAUI` or `Blazor` working directory under `.agents/dotnet-maui/<app-name>/`
using progressive levels:

1. **Stub level** (default): writes `App.razor`, `MainLayout.razor`, `Pages/Index.razor` page stubs.
2. **MAUI level** (`--dotnet`): runs `dotnet new maui -n <app-name>` in that directory.
3. **Blazor level** (`--blazor`): runs `dotnet new blazorserver -n <app-name>` in that directory.

## Usage

```bash
python scripts/scaffold.py --name MyApp              # stubs only
python scripts/scaffold.py --name MyApp --dotnet     # dotnet new maui
python scripts/scaffold.py --name MyApp --blazor     # dotnet new blazorserver
python scripts/scaffold.py --list-examples           # show bundled samples
python scripts/scaffold.py --show-references         # show references tree
python scripts/scaffold.py --template --name MyApp   # copy customisable template
python scripts/scaffold.py --name MyApp --dry-run    # preview without writing
```

## Generate

See `scripts/scaffold.py` — run it from the project that should receive the
`.agents/dotnet-maui/` directory.
