cd "$HOME\Projects\FacelessStudioAI"

Get-Clipboard -Raw |
    Set-Content -Encoding UTF8 `
    ".\integrations\google-flow\App.tsx"
