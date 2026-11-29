# App.razor

> Mirrors: `.agents/dotnet-maui/<app-name>/App.razor`

The root component. Sets up the `Router` and default layout.

```razor
<Router AppAssembly="@typeof(App).Assembly">
    <Found Context="routeData">
        <RouteView RouteData="@routeData" DefaultLayout="@typeof(MainLayout)" />
    </Found>
    <NotFound>
        <PageTitle>Not found</PageTitle>
        <LayoutView Layout="@typeof(MainLayout)">
            <p>Sorry, nothing was found at this address.</p>
        </LayoutView>
    </NotFound>
</Router>
```
