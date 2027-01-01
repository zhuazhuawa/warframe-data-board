# 一键更新：从 Digital Extremes 官方接口重新抓一遍，重生成「打开看板.html」
# 只用 Python 标准库，不需要 pip 装任何东西。

$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $root

function Say($text, $color = 'Gray') { Write-Host $text -ForegroundColor $color }

Say ""
Say "  Warframe 官方动态看板 · 一键更新" 'Yellow'
Say "  ------------------------------------" 'DarkGray'

# ---------- 1. 找 Python（3.9 以上即可） ----------
Say "[1/3] 查找 Python ..."
$tries = @()
$tries += ,@('py', @('-3'))
$tries += ,@('python', @())
$tries += ,@('python3', @())
if ($env:LOCALAPPDATA) {
    $found = Get-ChildItem -Path "$env:LOCALAPPDATA\Programs\Python" -Filter python.exe -Recurse -ErrorAction SilentlyContinue
    foreach ($f in $found) { $tries += ,@($f.FullName, @()) }
}
# 覆盖「装到盘符根目录、但没勾 PATH」的情况
foreach ($dir in Get-ChildItem -Path ($env:SystemDrive + '\') -Filter 'Python3*' -Directory -ErrorAction SilentlyContinue) {
    $cand = Join-Path $dir.FullName 'python.exe'
    if (Test-Path -LiteralPath $cand) { $tries += ,@($cand, @()) }
}

$exe = $null
$exeArgs = @()
foreach ($t in $tries) {
    $name = $t[0]
    $extra = @($t[1])
    if (-not (Get-Command $name -ErrorAction SilentlyContinue) -and -not (Test-Path -LiteralPath $name)) { continue }
    try {
        $probe = & $name @extra -c "import sys;print(sys.version_info[0]*100+sys.version_info[1])" 2>$null
        if ($LASTEXITCODE -eq 0 -and [int]$probe -ge 309) { $exe = $name; $exeArgs = $extra; break }
    } catch { }
}

if (-not $exe) {
    Say ""
    Say "  未检测到 Python。更新数据需要 Python 3.9 或更高版本。" 'Red'
    Say "  安装时请勾选 Add python.exe to PATH：" 'Gray'
    Say "    https://www.python.org/downloads/" 'Cyan'
    Say ""
    exit 1
}
$ver = & $exe @exeArgs -c "import sys;print('%d.%d.%d' % sys.version_info[:3])" 2>$null
Say "      已找到 Python $ver" 'Green'

# ---------- 2. 抓数据 ----------
Say "[2/3] 下载数据 ..." 'Gray'
Say "      官方部分：worldState + Public Export，来自 Digital Extremes 自己的服务器。" 'DarkGray'
Say "      行情部分：warframe.market 的公开成交统计（限速请求，20 小时内复用缓存）。" 'DarkGray'
Say "      首次运行需要抓取全部可交易物品，约需半小时；此后仅补齐过期部分，耗时较短。" 'DarkGray'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONUTF8 = '1'
& $exe @exeArgs -m wfboard all
if ($LASTEXITCODE -ne 0) {
    Say ""
    Say "  抓取失败：请检查网络连接后重试。" 'Red'
    exit 1
}

# ---------- 3. 完成 ----------
$site = Join-Path $root '打开看板.html'
if (-not (Test-Path -LiteralPath $site)) {
    Say "  未生成看板文件，请查看上方错误信息。" 'Red'
    exit 1
}
$kb = [math]::Round((Get-Item -LiteralPath $site).Length / 1KB, 0)
Say "[3/3] 看板已生成：打开看板.html（${kb} KB）" 'Green'
Say ""
Say "  双击「打开看板.html」即可查看。" 'Yellow'
exit 0
