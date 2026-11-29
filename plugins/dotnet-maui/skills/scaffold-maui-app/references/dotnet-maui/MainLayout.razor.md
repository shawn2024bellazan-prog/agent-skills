# MainLayout.razor

> Mirrors: `.agents/dotnet-maui/<app-name>/MainLayout.razor`

The default layout wrapper rendered around every page.

```razor
@inherits LayoutComponentBase

<div class="page">
    <main>
        <article class="content px-4">
            @Body
        </article>
    </main>
</div>
```
