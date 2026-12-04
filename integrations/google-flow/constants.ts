Get-Clipboard -Raw |
    Set-Content -Encoding UTF8 `
    ".\integrations\google-flow\constants.ts"
