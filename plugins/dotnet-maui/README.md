# dotnet-maui plugin

Reference for the `.agents/dotnet-maui/` directory: scaffold a .NET MAUI or
Blazor working directory with progressive disclosure.

## Install

```text
/plugin marketplace add <path-to-agent-skills-checkout>
/plugin install dotnet-maui
```

## Use

```text
/scaffold-maui-app
```

Or let the agent match it when you ask to create a MAUI or Blazor app.

## Levels

| Flag | What it creates |
|------|-----------------|
| *(none)* | Razor page stubs (no .NET required) |
| `--dotnet` | Runs `dotnet new maui` in a working directory |
| `--blazor` | Runs `dotnet new blazorserver` in a working directory |
