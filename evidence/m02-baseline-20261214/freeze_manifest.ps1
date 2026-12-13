$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$imagesDir = Join-Path $root 'images'
$casePath = Join-Path $root 'case-design.csv'
$sourcePath = Join-Path $root 'source-attribution.csv'
$manifestPath = Join-Path $root 'frozen-manifest.csv'
$receiptPath = Join-Path $root 'freeze-receipt.json'

if ((Test-Path -LiteralPath $manifestPath) -or (Test-Path -LiteralPath $receiptPath)) {
  throw 'Freeze outputs already exist; preserve and review them before any rerun.'
}
if (Test-Path -LiteralPath (Join-Path $root 'detector-run.json')) {
  throw 'Detector output exists before freeze; refusing to label after inference.'
}
Add-Type -AssemblyName System.Drawing
$classes = @('apple','banana','beef','bell pepper','cabbage','carrot','chicken','chili','crab','egg','eggplant','garlic','ginger','jalapeno','kiwi','lemon','lettuce','mango','mushroom','onion','oyster','pea','pork','potato','rice','salmon','shrimp','spinach','tofu','tomato')
$cases = @(Import-Csv -LiteralPath $casePath)
$sources = @(Import-Csv -LiteralPath $sourcePath)
$sourceByFile = @{}
foreach ($source in $sources) {
  if ([string]::IsNullOrWhiteSpace($source.file) -or $source.file.StartsWith(' ')) { throw 'Invalid source filename in source-attribution.csv.' }
  if ($sourceByFile.ContainsKey($source.file)) { throw "Duplicate source row: $($source.file)" }
  $sourceByFile[$source.file] = $source
}
if ($cases.Count -ne 14 -or $sources.Count -ne 14) { throw 'Expected exactly 14 curated cases and source rows.' }
$rows = [System.Collections.Generic.List[object]]::new()
$seenHashes = @{}
foreach ($case in ($cases | Sort-Object { [int]$_.run_order })) {
  $file = Join-Path $imagesDir $case.file
  if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing image: $($case.file)" }
  if (-not $sourceByFile.ContainsKey($case.file)) { throw "Missing attribution: $($case.file)" }
  if ([string]::IsNullOrWhiteSpace($sourceByFile[$case.file].commons_page) -or [string]::IsNullOrWhiteSpace($sourceByFile[$case.file].license)) { throw "Incomplete attribution: $($case.file)" }
  if ($case.target_truth -notin @('PRESENT','ABSENT')) { throw "Invalid target truth: $($case.case_id)" }
  $image = [System.Drawing.Image]::FromFile($file)
  try { $width = $image.Width; $height = $image.Height } finally { $image.Dispose() }
  if ($width -lt 720 -or $height -lt 720) { throw "Image too small for this baseline: $($case.file) ($width x $height)" }
  $hash = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant()
  if ($seenHashes.ContainsKey($hash)) { throw "Exact duplicate image: $($case.file) and $($seenHashes[$hash])" }
  $seenHashes[$hash] = $case.file
  $present = @()
  if ($case.target_truth -eq 'PRESENT') { $present = @($case.target_class) }
  $truth = [ordered]@{}
  foreach ($className in $classes) { $truth[$className] = if ($present -contains $className) { 'PRESENT' } else { 'ABSENT' } }
  $absent = @($classes | Where-Object { $present -notcontains $_ })
  $source = $sourceByFile[$case.file]
  $rows.Add([pscustomobject]@{
    run_order = [int]$case.run_order
    case_id = $case.case_id
    file = $case.file
    bytes = (Get-Item -LiteralPath $file).Length
    pixel_width = $width
    pixel_height = $height
    sha256 = $hash
    case_role = $case.case_role
    target_class = $case.target_class
    target_truth = $case.target_truth
    food_form = $case.food_form
    visual_context = $case.visual_context
    expected_present_supported_classes = ($present -join ';')
    expected_absent_supported_classes = ($absent -join ';')
    all_30_supported_class_truth_json = (ConvertTo-Json -InputObject $truth -Compress)
    truth_basis = $case.label_basis
    independent_human_adjudication = 'NO'
    source_title = $source.commons_title
    source_page = $source.commons_page
    source_creator = $source.creator
    source_license = $source.license
    source_license_url = $source.license_url
    source_pixel_dimensions = "$($source.source_width)x$($source.source_height)"
  })
}
$rows | Export-Csv -LiteralPath $manifestPath -Encoding utf8
$manifestHash = (Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash.ToLowerInvariant()
$receipt = [ordered]@{
  protocol = 'M-02 bounded integrated-pipeline diagnostic; not the full 30-class cohort'
  frozen_at_utc = [DateTime]::UtcNow.ToString('o')
  frozen_before_inference = $true
  cases = $rows.Count
  positives = @($rows | Where-Object { $_.case_role -eq 'positive' }).Count
  hard_negative_and_oos_controls = @($rows | Where-Object { $_.case_role -ne 'positive' }).Count
  supported_classes_in_scope = @('lemon','chicken','rice')
  all_30_classes_labeled_per_case = $true
  confidence_threshold = 0.20
  checkpoint_sha256 = '06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f'
  manifest_sha256 = $manifestHash
  source_attribution_sha256 = (Get-FileHash -LiteralPath $sourcePath -Algorithm SHA256).Hash.ToLowerInvariant()
  label_method = 'Assistant pre-inference visual review with Commons page/description cross-check; not independent human adjudication.'
  exact_duplicate_hashes = $seenHashes.Count
  near_duplicate_review = 'Human visual screening; no near-duplicate pair identified. No perceptual-hash audit claimed.'
}
$receipt | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $receiptPath -Encoding utf8
$receipt | ConvertTo-Json -Depth 6
