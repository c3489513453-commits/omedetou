Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

function Show-ServiceStartup {
    param([string]$Title, [string]$Message)
    $script:startupForm = New-Object System.Windows.Forms.Form
    $script:startupForm.Text = $Title
    $script:startupForm.ClientSize = New-Object System.Drawing.Size(450, 120)
    $script:startupForm.StartPosition = 'CenterScreen'
    $script:startupForm.FormBorderStyle = 'FixedDialog'
    $script:startupForm.MaximizeBox = $false
    $script:startupLabel = New-Object System.Windows.Forms.Label
    $script:startupLabel.Location = New-Object System.Drawing.Point(20, 18)
    $script:startupLabel.Size = New-Object System.Drawing.Size(410, 55)
    $script:startupLabel.Text = $Message
    $bar = New-Object System.Windows.Forms.ProgressBar
    $bar.Location = New-Object System.Drawing.Point(20, 82)
    $bar.Size = New-Object System.Drawing.Size(410, 14)
    $bar.Style = 'Marquee'
    $script:startupForm.Controls.AddRange(@($script:startupLabel, $bar))
    $script:startupForm.Show()
    [System.Windows.Forms.Application]::DoEvents()
}
function Update-ServiceStartup {
    param([string]$Message)
    if ($script:startupForm -and -not $script:startupForm.IsDisposed) {
        $script:startupLabel.Text = $Message
        [System.Windows.Forms.Application]::DoEvents()
    }
}
function Close-ServiceStartup {
    if ($script:startupForm -and -not $script:startupForm.IsDisposed) { $script:startupForm.Close() }
}
