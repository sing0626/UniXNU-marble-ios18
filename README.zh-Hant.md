# UniXNU Marble · iOS 18

[English](README.md) · **繁體中文**

適用於 **POCO F5／Redmi Note 12 Turbo**（`marble`、Snapdragon SM7475、Adreno 725）的 **iOS 18.7.11（22H384）** 實驗性移植。本倉庫 fork 自 [FoXLinne/UniXNU_marble](https://github.com/FoXLinne/UniXNU_marble)。[iOS 16 移植](https://github.com/sing0626/UniXNU-marble)已停止維護。

**本地測試裝置已實機運行 iOS 18.7.11，驗證真雙卡 5G NSA 數據上網、2.4 GHz Wi-Fi 與已恢復的 5 GHz 掃描（`NTM_TW220` BDF）、6.5 小時夜間休眠喚醒零跌線，以及透過 AppSync 22H384 安裝並啟動開源無簽名 IPA；但尚未適合作為日常主力手機（語音／VoLTE 與 5 GHz 實連吞吐量長測仍待驗證）。** 下表只採用我們 12 月 16 至 20 日的本地實機紀錄（`v83` 至 `run13`）。FoXLinne 僅列為原始碼的上游來源，不作為下表的測試依據。本地候選版本的結果不代表已在此公開 fork 的全新建置中單獨重現。

## 裝置功能狀態

| 功能 | 狀態 | 已觀察到的結果 | 限制與待驗證項目 |
| --- | --- | --- | --- |
| 開機與儲存 | 已實機觀察 | v83 已掛載 SystemOS，並啟動 SpringBoard 與 backboardd。 | 不宣稱已驗證 Data 容量、分割區遷移或多次冷開機。 |
| 螢幕顯示 | 已實機觀察；已補 20:9 模式 | 第 6 輪已顯示鎖定畫面與主畫面（`1080 × 2400`）；TestUFO 瀏覽器回報 120 Hz。`MarbleScanout.cpp` 補加 20:9 直接縮放模式（`1125 × 2500`、`960 × 2133`），`run12` 已通過 6.5 小時夜間喚醒驗證。 | 120 Hz 是瀏覽器測試讀值，未獨立量測面板，也不代表可持續維持 120 Hz。完整亮度範圍尚未驗證。 |
| 觸控、鍵盤與實體按鍵 | 基本觸控與鍵盤可用 | 控制中心可點按，鍵盤輸入正常；`MarblePhoneUI.m`（`dfbf2c95`）加入聽寫可用性回呼節流以減少打字卡頓。 | 尚無完整手勢與實體按鍵的驗收紀錄。 |
| GPU 與系統介面 | 部分觀察；已收錄渲染修補檔 | 裝置可渲染鎖定畫面、主畫面與 Safari 等介面。`patches/nativemetal/` 已收錄 3 份 NativeMetal 渲染修復 backport patch（IOSurface 呈現／程式識別、indirect texture heap、無協定 metallib 路徑），`MarbleMetal.c` 亦加入可選 overlay `ENOENT` 容錯。 | 尚未在此公開 fork 的全新建置上驗證持續遊戲與長時間繪圖效能。 |
| 影片播放 | 尚未驗證 | 本表未確認本地影片播放結果。 | 編解碼格式、解析度與掉幀情況尚未驗證。 |
| Wi-Fi 與 AirDrop | 2.4 GHz 正常；5 GHz 掃描已恢復（`run13`） | 2.4 GHz 可穩定連線並載入 HTTPS 網站；亦已驗證純 Wi-Fi 公鑰 SSH 通道。`run13` 改用上游 `LITE`-native `NTM_TW220`（`qmi-chip-id=18`）BDF 後，5 GHz 由 1 個 AP（`-83 dBm`）恢復至 55–61 個 AP（12–13 頻道含 DFS，最強 `-39` 至 `-41 dBm`），並於 `nw_cfg80211_control.c` 跳過 6 GHz 泛掃、`MarbleWifiNet.cpp` 改為動態 2.4/5 GHz 頻道表（補齊 DFS 52–144），同時停用 `org.unixnu.marblediag`（30 秒 jetsam 重啟迴圈）。 | 尚待實機連入 5 GHz AP 驗證吞吐量與長時間穩定性；`NTM_TW220` 在 2.4 GHz 近距離讀數較 `orig18` 低約 17 dB（`-27` 至 `-28 dBm`）。原廠 Android `bd_m16tgfgl.elf` 會令 `LITE` 版 `amss.bin` 觸發 `MHI_CB_EE_RDDM`。AirDrop 尚未驗證。 |
| 藍牙 | 部分可用；已收錄發佈與關機修復 | 第 6 輪確認藍牙可開關並搜尋到附近主機；`dfbf2c95` 補上 `MarbleBluetoothRadio` IOService 發佈與非阻塞關機修復。 | 與該主機配對失敗；音訊與配件相容性尚未驗證。 |
| USB 與除錯 | 已觀察到除錯連線 | 本地測試流程曾成功擷取裝置除錯紀錄。 | 不宣稱已驗證一般 iOS USB 配對、熱插拔恢復或鎖定畫面下的行為。 |
| 揚聲器與觸覺回饋 | 上下揚聲器皆有聲，音量偏低 | 維護者實際聆聽，確認上方與下方揚聲器均可出聲，但音量偏低。 | 尚未驗證鎖定畫面後的播放與實體觸覺回饋。 |
| 行動通訊與 SIM | Phase 1 雙卡 5G 數據可用 | `run12`（`MARBLE_VOICE_INPUTS=0`，Fixes A–H）已讓兩張實體 USIM 同時註冊 LTE／5G NSA（`-90 dBm`）、雙雙顯示營運商名稱，並確認關閉 Wi-Fi 下可直接透過 5G NSA 瀏覽網頁。 | Phase 2 語音通話、簡訊與 VoLTE 尚未實作。 |
| 電池、充電與睡眠 | 已驗證 6.5 小時夜間喚醒 | 6.5 小時過夜監控紀錄 `391/391` 次取樣皆無基帶掉線且可正常亮屏喚醒；唯讀檢查可讀取電量、電壓、電流、溫度與 USB 供電。 | 完整充電曲線、快充與熱插拔行為尚未驗證。 |
| App 安裝（AppSync 22H384） | 可安裝無簽名開源 IPA | 在 `AppSync.m` 補齊 `application-identifier` 修復觸發後，已透過機上 `unixnu-appinst` 成功安裝並啟動未加密開源 IPA（`SimpMusic 2.8.0`）。 | 不支援加密 App Store／FairPlay IPA 及 Apple ID 登入；目標 IPA 須符合 `MinimumOSVersion <= 18.7.11`。 |
| 相機、定位與其他感測器 | 尚未驗證 | 本表未確認相關本地功能測試結果。 | 目前不宣稱支援。 |

## 公開發布規範

- **允許公開：**來源與再散布權明確的自有原始碼及修補檔、經審查的建置設定、文件、合成測試資料，以及去識別化的測試摘要。須保留[授權與署名聲明](LICENSE)。
- **禁止公開：**iOS 系統映像、IPSW、啟動映像、無再散布權的專有韌體與二進位驅動程式、裝置備份或分割區傾印（含 EFS／NV／Data）、未整理的實機紀錄或擷取資料、帳密與簽署金鑰、硬體識別資訊（含 IMEI、序號與 MAC 位址）、個人資料及未審查的建置產物。
- 此規範適用於提交、PR、Issue、Actions 產物、GitHub Releases 及外部下載連結。**授權或隱私狀態不明，一律不得上傳。** 需自行提供的輸入檔案只保留在本地。

## 建置與專案紀錄

- [建置環境與本地輸入](docs/BUILDING.md) · [工作區指南](docs/WORKSPACE.md) · [除錯說明](docs/DEBUG.md)
- [上游歷史紀錄與獨立的本地基頻附錄](docs/IOS18-PORT.md) · [UniXNU 移植紀錄](porting.toml) · [沿用的工作區中繼資料（非本地測試結果）](CURRENT.json)
- [修補檔來源](patches/README.md) · [NativeMetal 渲染修補檔](patches/nativemetal/README.md) · [Phase 1 基頻修復 A–H](scripts/cellular_phase1/README.md) · [AppSync 22H384 工具鏈](scripts/appsync/README.md) · [NativeMetal 配套分支](https://github.com/FoXLinne/NativeMetal/tree/port/marble-a725-ios18)

本倉庫提供原始碼，並非可下載刷入的 ROM。建置與測試結果須註明確切候選版本與原始碼修訂版本。
