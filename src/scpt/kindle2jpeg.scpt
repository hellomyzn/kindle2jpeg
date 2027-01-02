on run argv
    -- デフォルト値
    set bookName to "Untitled Bookname"
    set pageCount to 0

    -- 引数パース
    set i to 1
    repeat while i ≤ (count of argv)
        set a to item i of argv as text
        if a is "-b" or a is "--book" then
            set bookName to item (i + 1) of argv as text
            set i to i + 1
        else if a is "-p" or a is "--pages" then
            try
                set pageCount to (item (i + 1) of argv) as integer
                set i to i + 1
            on error
                display dialog "ERROR: --pages には数値を指定してください。" buttons {"OK"} default button "OK"
                return
            end try
        else if a is "-h" or a is "--help" then
            set usage to "Usage: osascript KindleShots.applescript [options]

Options:
  -b, --book <name>     本の名前
  -p, --pages <int>     撮影するページ数
  -h, --help            このヘルプを表示

Example:
  osascript KindleShots.applescript -b 'Deep Work' -p 25"
            do shell script "echo " & quoted form of usage
            return
        end if
        set i to i + 1
    end repeat

    -- 基本設定(リポジトリ直下の.env、Git管理対象外、Pythonパイプラインと共用で上書き可能。
    -- .envが無い/値が空の項目はここのデフォルト値を使う。詳細は.env.exampleを参照)
    -- このファイル(src/scpt/kindle2jpeg.scpt)から2階層上がリポジトリルート。
    set scptDirPosix to do shell script "dirname " & quoted form of (POSIX path of (path to me))
    set repoRootPosix to do shell script "cd " & quoted form of (scptDirPosix & "/../..") & " && pwd"
    set envValues to do shell script "cd " & quoted form of repoRootPosix & ¬
        " && set -a && { [ -f .env ] && source .env; } 2>/dev/null; " & ¬
        "echo \"${SAVE_TO_LOCATION}|${WINDOW_POSITION_X}|${WINDOW_POSITION_Y}|${WINDOW_SIZE_WIDTH}|${WINDOW_SIZE_HEIGHT}|${TITLE_BAR_HEIGHT}|${PAGE_KEY_CODE}\""
    set AppleScript's text item delimiters to "|"
    set envParts to text items of envValues
    set AppleScript's text item delimiters to ""

    set saveToLocation to item 1 of envParts
    if saveToLocation is "" then set saveToLocation to repoRootPosix & "/src/python/data/kindle-screenshots/00_screenshot/"

    -- left top position
    set windowPositionX to item 2 of envParts
    if windowPositionX is "" then set windowPositionX to "10"
    set windowPositionY to item 3 of envParts
    if windowPositionY is "" then set windowPositionY to "20"

    -- width, height
    set windowSizeWidth to item 4 of envParts
    if windowSizeWidth is "" then set windowSizeWidth to "835"
    set windowSizeHeight to item 5 of envParts
    if windowSizeHeight is "" then set windowSizeHeight to "1040"
    set windowSize to {windowSizeWidth as integer, windowSizeHeight as integer}

    -- ウィンドウ上端からタイトルバー分を除いた本文開始位置までのオフセット(pt)
    set titleBarHeight to item 6 of envParts
    if titleBarHeight is "" then set titleBarHeight to "28"
    set titleBarHeight to titleBarHeight as integer

    set pageKeyCode to item 7 of envParts
    if pageKeyCode is "" then set pageKeyCode to "125"
    set pageKeyCode to pageKeyCode as integer

    -- 保存フォルダを作成
    set bookFolderPath to saveToLocation & bookName & "/"
    try
        do shell script "mkdir -p " & quoted form of bookFolderPath
    on error errMsg
        display dialog "保存フォルダの作成に失敗しました: " & errMsg buttons {"OK"} default button "OK"
        return
    end try

    set baseFilePath to bookFolderPath & bookName

    -- Kindle 起動・前面化
    try
        tell application "Amazon Kindle"
            if it is not running then
                launch
                delay 3.0
            end if
            activate
        end tell
        delay 0.5
    on error errMsg
        display dialog "Kindleアプリが見つかりません: " & errMsg buttons {"OK"} default button "OK"
        return
    end try

    -- ウィンドウ位置・サイズ設定
    -- screenshotRegionは、実際に適用されたウィンドウの位置・サイズから算出する
    -- (macOS側でクランプされる可能性があるため、指定値ではなく実測値を使う)
    -- windowPositionはメインディスプレイに設定されている方ではなく、常に内蔵ディスプレイ基準にする
    -- (外部ディスプレイをメインディスプレイに設定していても、いつも使う内蔵ディスプレイ側で撮影するため)
    -- ディスプレイ構成はページ撮影中に変わらない前提のため、ページ送りループ内では呼ばずここで1回だけ取得する
    -- get_builtin_display_origin.js自体は内部エラーを"0,0"にフォールバックするが、
    -- osascriptコマンドの起動自体が失敗するケース(バイナリ不在・JXAポリシー無効化等)もあるため、
    -- ここでも同様にtry/on errorで捕捉し、失敗時はオフセット無し(従来のメインディスプレイ基準)にフォールバックする
    set builtinOffsetX to 0
    set builtinOffsetY to 0
    try
        set builtinDisplayOrigin to do shell script "osascript -l JavaScript " & quoted form of (scptDirPosix & "/get_builtin_display_origin.js")
        set AppleScript's text item delimiters to ","
        set builtinOriginParts to text items of builtinDisplayOrigin
        set AppleScript's text item delimiters to ""
        set builtinOffsetX to item 1 of builtinOriginParts as integer
        set builtinOffsetY to item 2 of builtinOriginParts as integer
    on error errMsg
        display dialog "内蔵ディスプレイの検出に失敗したため、メインディスプレイ基準で撮影します: " & errMsg buttons {"OK"} default button "OK"
    end try
    set windowPosition to {(windowPositionX as integer) + builtinOffsetX, (windowPositionY as integer) + builtinOffsetY}

    set screenshotRegion to {0, 0, 0, 0}
    try
        tell application "System Events"
            tell process "Amazon Kindle"
                tell window 1
                    set position to windowPosition
                    set size to windowSize
                    set actualPosition to position
                    set actualSize to size
                end tell
            end tell
        end tell
        set screenshotRegion to {item 1 of actualPosition, (item 2 of actualPosition) + titleBarHeight, item 1 of actualSize, (item 2 of actualSize) - titleBarHeight}
        delay 0.5
    on error errMsg
        display dialog "ウィンドウ操作に失敗しました: " & errMsg buttons {"OK"} default button "OK"
    end try

    -- ページごとにスクリーンショット
    repeat with i from 1 to pageCount
        tell application "Amazon Kindle" to activate
        delay 0.2

        set imgPath to baseFilePath & "_Page" & i & ".jpg"
        set shellCMD to "screencapture -R" & (item 1 of screenshotRegion) & "," & (item 2 of screenshotRegion) & "," & (item 3 of screenshotRegion) & "," & (item 4 of screenshotRegion) & " -t jpg " & quoted form of imgPath
        try
            do shell script shellCMD
        on error errMsg
            display dialog "スクリーンショットに失敗しました: " & errMsg buttons {"OK"} default button "OK"
            return
        end try

        delay 1.0
        tell application "System Events" to key code pageKeyCode
        delay 1.0
    end repeat

    display dialog "スクリーンショット完了: " & bookFolderPath buttons {"OK"} default button "OK"
end run
