# 🔍 雪莉 Sherry — 自己架一隻 AI 名偵探 Discord 機器人

雪莉是[「魔女機器人」系列](https://github.com/shioneko404/witch-bots)裡的名偵探：在 Discord 裡 @她 就能聊天、問問題，她會自己上網搜尋、讀你貼的網頁、看圖片，最後附上來源。說話照原作的口吻，客氣又元氣、碰到謎題就興奮，但答案一定要正確。

這個專案是 [Dango](https://github.com/zhiro-labs/dango) 的修改版。AI 用的是 Google Gemini。**每個人用自己申請的免費 Gemini 金鑰**，所以照下面的教學做，你就能在自己的伺服器養一隻雪莉。

> 這是粉絲自製的專案，與《魔法少女ノ魔女裁判》及其官方沒有任何關係。雪莉的名字與人設取自該作角色，**角色圖片的版權屬於原作**，所以這裡不附頭像，請自己準備。

**目錄**

- [雪莉和原版有什麼不同](#雪莉和原版有什麼不同)
- [你需要準備](#你需要準備)
- [步驟一：建立 Discord 機器人](#步驟一建立-discord-機器人)
- [步驟二：申請免費的 Gemini 金鑰](#步驟二申請免費的-gemini-金鑰)
- [步驟三：安裝 uv](#步驟三安裝-uv)
- [步驟四：下載雪莉](#步驟四下載雪莉)
- [步驟五：填設定檔](#步驟五填設定檔)
- [步驟六：啟動](#步驟六啟動)
- [步驟七：邀請雪莉進伺服器](#步驟七邀請雪莉進伺服器)
- [步驟八：讓雪莉 24 小時開著](#步驟八讓雪莉-24-小時開著雲端主機)
- [怎麼跟雪莉說話](#怎麼跟雪莉說話)
- [指令](#指令)
- [改雪莉的個性或換 AI 模型](#改雪莉的個性或換-ai-模型)
- [想讓雪莉查更快（付費）](#想讓雪莉查更快gemini-付費google-搜尋)
- [常見問題](#常見問題)
- [授權與致謝](#授權與致謝)

---

## 雪莉和原版有什麼不同

| 修改 | 說明 |
|---|---|
| **雪莉的人設** | 內建照原作寫的個性設定（`config/chat_sys_prompt.txt.example`）：客氣又元氣的口吻、信條「站在有趣的一邊」、碰到謎題就興奮、力氣大到能捏爆蘋果、老愛懷疑漢娜；認得牢屋敷每個人的個性和說話方式，不主動劇透；適量用 emoji，不用制式開場白和客服腔。另外預設繁體中文、查不到就老實說、不捏造來源、不亂標記人。 |
| **設定都先幫你填好** | `.env.example` 已經是雪莉的設定：Gemini Flash 模型、開啟免費的 DuckDuckGo 搜尋和讀網頁功能、限制每次送出的對話長度。你只要填 Discord Token 和 Gemini 金鑰。 |
| **劇透模式** | 預設雪莉只知道官方公開的五個魔法（諾亞、亞里沙、雪莉、漢娜、梅露露），其他人的魔法會說「還在調查」。開了劇透模式的伺服器，她才知道全部人的魔法（被問到才說）。設定方法見下方「改雪莉的個性」。 |
| **每日聊天上限** | 也架了[魔女機器人](https://github.com/shioneko404/witch-bots)時，可以用典獄長的 `/聊天上限` 替指定的伺服器設定雪莉每天最多回幾句（跟魔女們分開算），也可以改成每幾小時重置一次；沒設定的伺服器不受限制。 |
| **@everyone 不會吵醒雪莉** | 原版有人 @everyone 或 @here 時也會回話（等於每次公告都花一次額度）。雪莉只在被直接 @ 時回應。 |
| **重要設定只有主人能改** | 私訊白名單、對話長度、時區、狀態文字這些設定會影響所有伺服器，改成只有機器人的擁有者（就是你）能用。 |
| **指令全部中文化** | 斜線指令、選項和回覆都翻成繁體中文，例如原版的 `/newchat` 是 `/新對話`、`/addchannel` 是 `/新增頻道`。 |
| **紀錄不再列出每則訊息** | 原版會把看到的每一則訊息的發言者寫進紀錄，雪莉只記錄她要回覆的訊息。 |

改過的程式碼都標有「Sherry local patch」註解。

---

## 你需要準備

- **一台能一直開著的電腦或雲端主機**：Windows、Mac、Linux 都可以。電腦關機雪莉就會下線。記憶體建議 1GB 以上可用。
- **一個 Google 帳號**：申請免費的 Gemini 金鑰用。
- **一個 Discord 帳號**，以及你要放雪莉的伺服器的「管理伺服器」權限。

不用自己裝 Python，下面的 uv 會自動幫你裝好。

---

## 步驟一：建立 Discord 機器人

1. 打開 [Discord Developer Portal](https://discord.com/developers/applications)（Discord 開發者平台），登入後按右上角的「**＋ 建立**」（英文介面是 Create）→「**建立空白應用程式**」（Create blank app）。也可以直接按「應用程式」標題旁的「**新建應用程式**」（New Application）。
   - 取個名字（例如「雪莉」）。如果有「**團隊**」（Team）選項，保持「**個人**」（Personal）就好，**不用建立團隊**。
   - 按「**建立**」（Create）就完成了，按下去就代表同意 Discord 的開發人員條款。
2. 在「**一般資訊**」（General Information）頁，記下「**應用程式 ID**」（Application ID），步驟七會用到。
3. 點左邊的「**機器人**」（Bot）：
   - 換上你準備好的頭像和名字。
   - 按「**重設權杖**」（Reset Token），跳出確認視窗時按「**確定要做！**」（Yes, do it!），再複製出現的權杖（Token）。
     > ⚠️ 權杖（Token）就是機器人的密碼。不要給任何人、不要貼到聊天室、不要上傳到 GitHub。外洩了就回來按「重設權杖」換一組。
   - 往下找到 **Privileged Gateway Intents**（特權意圖，中文介面也是顯示英文），打開 **Server Members Intent**（讀取伺服器成員）和 **Message Content Intent**（讀取訊息內容）兩個，再按下方的「**儲存變更**」（Save Changes）。
   - 「**公開機器人**」（Public Bot）**建議關掉**：開著的話別人也能把你的雪莉邀走，用的是你的 Gemini 額度。

---

## 步驟二：申請免費的 Gemini 金鑰

1. 打開 [Google AI Studio](https://aistudio.google.com/apikey)，用 Google 帳號登入。
2. 按「**建立 API 金鑰**」（英文介面是 Create API key），複製產生的那串金鑰。
   > ⚠️ 金鑰跟權杖（Token）一樣是密碼，不要給別人看。

**關於免費方案：**

- 免費方案有每分鐘、每天的使用次數上限。一般聊天很夠用，大家一起狂聊時雪莉可能會暫時回不了話，等一下就好。
- 免費方案送給 Gemini 的內容，Google 可能拿去改進服務（也可能有人工審閱）。**不要讓雪莉處理隱私或機密資料**。
- 不需要綁信用卡。如果你自己在 Google Cloud 開了付費，超過免費額度後就會開始收費，請留意。

---

## 步驟三：安裝 uv

[uv](https://docs.astral.sh/uv/) 是用來安裝和執行 Python 程式的工具，它會自動準備好雪莉需要的 Python 版本。

- **Windows**：按 Win 鍵，輸入 `PowerShell` 打開，貼上這行按 Enter：
  ```powershell
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```
- **Mac / Linux**：打開終端機，貼上這行按 Enter：
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```

裝完**把終端機關掉再重開**，輸入 `uv --version`，看到版本號就成功了。

---

## 步驟四：下載雪莉

**方法一（不用裝 git）**：在本頁上方按綠色的 **Code**（程式碼）按鈕 → **Download ZIP**（下載 ZIP），解壓縮到你想放的地方（例如 `文件\sherry`）。

**方法二（會用 git 的話）**：
```bash
git clone https://github.com/shioneko404/sherry-ai-bot.git sherry
```

接著在雪莉的資料夾裡打開終端機（Windows：在資料夾空白處按住 Shift 再按右鍵 →「在終端機中開啟」；Windows 10 是「在這裡開啟 PowerShell 視窗」），安裝需要的套件：

```bash
uv sync
```

第一次會下載比較久，等它跑完。

---

## 步驟五：填設定檔

1. 複製三個範例檔：
   - **Windows（PowerShell）**：
     ```powershell
     copy .env.example .env
     copy config\runtime.yml.example config\runtime.yml
     copy config\chat_sys_prompt.txt.example config\chat_sys_prompt.txt
     ```
   - **Mac / Linux**：
     ```bash
     cp .env.example .env
     cp config/runtime.yml.example config/runtime.yml
     cp config/chat_sys_prompt.txt.example config/chat_sys_prompt.txt
     ```
2. 用記事本（建議用 [VS Code](https://code.visualstudio.com/) 或 Notepad++）打開 `.env`，填這兩行，等號後面直接貼，不用加引號：
   ```env
   DISCORD_BOT_TOKEN=貼上步驟一的 Token
   FAST_API_KEY=貼上步驟二的 Gemini 金鑰
   ```
3. 存檔。其他設定都已經是雪莉的預設值，不用動。

> `.env` 和 `config/` 裡你自己的設定檔不會被上傳到 GitHub，也不會在更新時被覆蓋。

---

## 步驟六：啟動

- **Windows**：雙擊 `start-sherry.bat`。會開一個黑色視窗顯示紀錄，**不要關掉它**，關掉雪莉就下線了。
- **Mac / Linux**：
  ```bash
  chmod +x start-sherry.sh
  ./start-sherry.sh
  ```

第一次啟動會自動下載中日韓字型（約 100MB，用來把表格畫成圖片），要等一下。之後到 Discord 看到雪莉上線就成功了。

---

## 步驟七：邀請雪莉進伺服器

把下面網址的 `你的ApplicationID` 換成步驟一記下的應用程式 ID（Application ID），貼到瀏覽器打開，選你的伺服器：

```
https://discord.com/oauth2/authorize?client_id=你的ApplicationID&permissions=274878024704&scope=bot+applications.commands
```

這條網址已經勾好雪莉需要的權限：檢視頻道、傳送訊息、在討論串中傳送訊息、嵌入連結、附加檔案、讀取訊息歷史。

---

## 步驟八：讓雪莉 24 小時開著（雲端主機）

在 Linux 主機上，建議用 [pm2](https://pm2.keymetrics.io/) 讓雪莉當機自動重開、主機重開機也會自動啟動。照步驟三到五做完、`uv sync` 跑過之後：

```bash
# 安裝 Node.js 後再裝 pm2
sudo npm install -g pm2

# 在雪莉的資料夾裡啟動
pm2 start .venv/bin/python --name sherry --interpreter none -- main.py

# 設定開機自動啟動
pm2 save
pm2 startup        # 照它印出來的那行指令再執行一次
```

常用操作：`pm2 logs sherry` 看紀錄、`pm2 restart sherry` 重開（改了 `.env` 要重開才會生效）。

---

## 怎麼跟雪莉說話

| 方式 | 怎麼做 |
|---|---|
| **@雪莉** | 在任何雪莉看得到的頻道輸入 `@雪莉 幫我查一下……`。最常用的方式 |
| **專屬頻道** | 在某個頻道輸入 `/新增頻道`，之後那個頻道的每則訊息雪莉都會回，不用 @。適合開一個「委託雪莉」頻道；但每則訊息都會用到額度 |
| **私訊** | 先由你用 `/新增私訊對象` 把某人加進白名單，那個人才能私訊雪莉 |

她會參考頻道裡最近的對話，所以可以接著上一句問。想讓她忘掉前面的內容，輸入 `/新對話`。

---

## 指令

| 指令 | 誰能用 | 作用 |
|---|---|---|
| `/新對話` | 所有人 | 從這裡開始重新對話，雪莉會忽略之前的訊息 |
| `/新增頻道`、`/移除頻道` | 伺服器管理員 | 設定／取消「不用 @ 也會回」的頻道 |
| `/頻道清單` | 伺服器管理員 | 列出這個伺服器的專屬頻道 |
| `/新增私訊對象`、`/移除私訊對象`、`/私訊名單` | 只有你 | 管理可以私訊雪莉的人 |
| `/對話記憶` | 只有你 | 雪莉每次參考幾則之前的訊息 |
| `/時區` | 只有你 | 時區（預設 Asia/Taipei） |
| `/狀態文字` | 只有你 | 雪莉的狀態文字 |
| `/更新名稱紀錄` | 只有你 | 更新設定檔裡的頻道、使用者名稱 |
| `/深度思考`、`/技能` | 所有人 | 進階功能，要先在 `.env` 設定 `DEEP_MODEL`／開啟 `ENABLE_SKILLS` 才能用 |

「只有你」是指 Developer Portal 上這個機器人的擁有者。

---

## 改雪莉的個性或換 AI 模型

- **個性**：編輯 `config/chat_sys_prompt.txt`，存檔後重新啟動。用一般文字描述你希望她怎麼說話就好。
- **劇透模式**：人設裡以 `[劇透]` 開頭的行只在劇透模式出現、`[不劇透]` 開頭的只在一般模式出現。預設是一般模式；在 `.env` 的 `SPOILER_GUILDS` 填伺服器 ID（用逗號分隔，或填 `all`）就會開啟。如果你也架了[魔女機器人](https://github.com/shioneko404/witch-bots)，改填 `SPOILER_REDIS_URL`（跟魔女的 `WITCH_CHAT_REDIS_URL` 一樣），就能用典獄長的 `/劇透模式` 一起切換。
- **每日聊天上限**：填了 `SPOILER_REDIS_URL` 之後，用典獄長的 `/聊天上限 動作:雪莉上限 句數:50` 設定某個伺服器雪莉每天最多回幾句（存在 `wc:sherry-caps`，跟魔女們的句數分開算），`動作:雪莉不限` 取消。超過上限時雪莉會說一聲，之後當天不再回。沒設定的伺服器照舊。
  - **重置間隔**：用 `/聊天上限 動作:重置間隔 小時:6` 可以讓那個伺服器每 6 小時重置一次（1、2、3、4、6、8、12 小時，或每天一次），每天的句數會平均分到每一段（例如每天 48 句、每 6 小時重置 → 每段 12 句），時段從台灣時間 0 點開始算；用完時雪莉會說幾點再來。這個設定存在 `wc:periods`，跟魔女們共用。
- **模型**：`.env` 裡的 `FAST_MODEL`，格式是 `服務:模型名稱`。如果 Google 之後換了模型名稱、舊的不能用，到 [AI Studio](https://aistudio.google.com) 看現在有哪些 Flash 模型，把名稱換上去。
- **換別家 AI**：Dango 也支援 OpenAI、Anthropic Claude、本機的 Ollama 等等，把 `FAST_MODEL` 和 `FAST_API_KEY` 換掉就行。詳見 [Dango 文件](https://zhiro-labs.github.io/dango/features/models/)。

所有設定的說明在 [Dango 環境變數文件](https://zhiro-labs.github.io/dango/configuration/env-vars/)。

---

## 想讓雪莉查更快（Gemini 付費＋Google 搜尋）

免費設定下，雪莉查資料是「先用 DuckDuckGo 搜尋，再一頁一頁讀網頁」，每一步都要再問一次 Gemini，所以常要等幾十秒；Google 忙的時候還會一直重試。

願意花一點錢的話，可以改用 **Gemini 內建的 Google 搜尋**：搜尋和讀資料在 Google 那邊一次做完，快很多。

**費用**（2026 年 12 月的官方價格，以 [Gemini 價格頁](https://ai.google.dev/gemini-api/docs/pricing) 為準）
- Gemini 3.8 Flash：每 100 萬 token 輸入 0.75 美元、輸出 3.75 美元；**2027 年 1 月 1 日起漲一倍**。
- Google 搜尋：每月前 5,000 次免費，超過後每 1,000 次 14 美元。
- 粗估查一題約 0.01～0.02 美元（100 題約 1～2 美元），實際依問題和回答長短而定。

**做法**
1. 到 [AI Studio 的專案頁](https://aistudio.google.com/projects)，找到雪莉金鑰所在的專案，在帳單方案欄位（英文介面是 Billing Tier）按「設定帳單」（英文介面是 Set up billing），照指示選國家、填聯絡資料和付款方式。
2. 如果讓你選，建議選「**預付**」（英文介面是 Prepay），最低儲值 5 美元。錢用完雪莉就會停下來，不會被刷爆。不要開自動加值（Auto-reload），或開了也要設每月上限（Monthly Limit）。
3. 通常 10 分鐘內就會生效。接著把 `.env` 的這幾行改成：
   ```
   GEMINI_SEARCH=true
   GEMINI_URL_CONTEXT=true
   ENABLE_DUCKDUCKGO=off
   ENABLE_WEBSITE_TOOLS=off
   ```
4. 重新啟動雪莉。

注意：
- **免費方案不能用 Google 搜尋**。沒開付費就改這些設定，雪莉每次都會回 429 錯誤。
- 開了付費之後，這個專案的金鑰用量就會開始計費。雪莉如果是「公開機器人」，任何人邀她、@她 都會花你的錢，請記得關掉。
- 預付的金額 12 個月後過期，不能退款。Google Cloud 新帳戶的試用金不能用在 Gemini。
- 花了多少錢、還剩多少，到 [AI Studio 的花費頁](https://aistudio.google.com/spend) 看。

---

## 常見問題

**雪莉需要代理（Proxy）嗎？**
- 不需要。Gemini 不會擋雲端主機的 IP，直接跑就可以。（需要代理的是會播 YouTube 的機器人，例如[瑪格](https://github.com/shioneko404/margo-music-bot)。）

**雪莉在線上但不回話**
- 確認你有 **@她**（直接 @雪莉，不是 @everyone）。
- 確認步驟一的兩個 **Intent**（意圖）都有打開。
- 看黑色視窗或 `pm2 logs sherry` 的錯誤訊息。

**出現 429、quota（額度）、rate limit（速率限制）之類的錯誤**
- 免費額度暫時用完了。等一分鐘（每分鐘上限）或等到隔天（每日上限）就會恢復。
- 如果你把 `GEMINI_SEARCH` 改成 `true` 卻沒開付費，也會一直出現 429，見[想讓雪莉查更快](#想讓雪莉查更快gemini-付費google-搜尋)。

**出現 API key not valid（API 金鑰無效）**
- `.env` 的 `FAST_API_KEY` 貼錯了，或前後多了空白。改好後重新啟動。

**斜線指令沒出現**
- 剛啟動時 Discord 可能要等一段時間才會顯示，可以先重新整理 Discord（Ctrl+R）。

**怎麼更新**
- 用 git 下載的：在資料夾裡執行 `git pull` 再 `uv sync`，然後重新啟動。
- 用 ZIP 下載的：下載新的 ZIP，把舊資料夾的 `.env` 和 `config/` 裡的 `chat_sys_prompt.txt`、`runtime.yml` 複製過去。

---

## 授權與致謝

- 本專案沿用原作的 **MIT License**，詳見 [LICENSE](LICENSE)。
- 原作：[Dango](https://github.com/zhiro-labs/dango)（Chiao-Ke Hu、Zhiro Labs）。原始說明見 [README.zh-TW.md](README.zh-TW.md)（中文）、[README.upstream.md](README.upstream.md)（英文），完整文件在 [zhiro-labs.github.io/dango](https://zhiro-labs.github.io/dango)。
- 雪莉版的修改：見上方[雪莉和原版有什麼不同](#雪莉和原版有什麼不同)。

雪莉不是 Dango 的官方版本，也沒有受到原作者背書。覺得好用的話，請去幫原作的專案按顆星星 ⭐
