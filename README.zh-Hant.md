# UniXNU Marble · iOS 18

[English](README.md) · **繁體中文**

適用於 **POCO F5／Redmi Note 12 Turbo**（`marble`、Snapdragon SM7475、Adreno 725）的 **iOS 18.7.11（22H384）** 實驗性移植。本倉庫 fork 自 [FoXLinne/UniXNU_marble](https://github.com/FoXLinne/UniXNU_marble)。[iOS 16 移植](https://github.com/sing0626/UniXNU-marble)已停止維護。

## 鳴謝與貢獻歸屬

**非常感謝 [FoXLinne](https://github.com/FoXLinne)（`kaedehoshimi`）與上游 [UniXNU](https://github.com/UniXNU) 專案，完成整個 iOS 18.7.11（22H384）`marble` 核心移植**——包括 UEFI／DarwinBoot／RootStage、CPU 與 SMMU 啟動、UFS 與基礎 Data 佈局、顯示／背光、Goodix 觸控與實體按鍵、Adreno 725／GMU 搭配 [NativeMetal（`port/marble-a725-ios18`）](https://github.com/FoXLinne/NativeMetal/tree/port/marble-a725-ios18)、基礎 WCN6855 Wi-Fi／藍牙、AudioReach／ADSP／觸覺回饋、電源／電池管理，以及完整建置與除錯框架。

**本 fork（`sing0626`）** 在 FoXLinne 基礎之上的新增內容僅包括：

- **行動通訊 Phase 1 與 Phase 2**：雙卡 LTE／5G NSA 數據（`run12`，Fixes A–H）、雙向 VoLTE 通話、雙 IMS PDN、`MarbleCodecDevice` vtable、雙喇叭免提（`0x0029`）、`Receiver` HAL（`prec`）、聽筒 ↔ 免提即時切換，以及重複靜音 ↔ 解靜音修復（`phase2l_mute_fix`）。
- **Wi-Fi 與藍牙**：改用 `NTM_TW220` BDF 支援 5 GHz Wi-Fi、動態 2.4/5 GHz + DFS 52–144 頻道表、跳過 6 GHz 泛掃、停用 `org.unixnu.marblediag`，以及 `MarbleBluetoothRadio` 發佈與非阻塞關機修復（`dfbf2c95`）。
- **儲存、顯示、輸入與 GPU**：還原 `phase2m_storage` 64 GiB Data 容量回報（`disk0`/`disk1s1`）、20:9 直接縮放顯示模式（`1125 × 2500`、`960 × 2133`）、聽寫可用性節流（`MarblePhoneUI.m`）、收錄 NativeMetal 渲染修復 backport patch（`patches/nativemetal/`），以及 `MarbleMetal.c` 可選 `ENOENT` 容錯。
- **App 安裝與 rootless `/var/jb`**：AppSync 22H384 工具鏈（`unixnu-appinst`、`MarbleInstaller v1.2`）及 Procursus（`/var/jb`）+ Sileo 2.5.1 GUI 裝套件（經 `marble-aptd` 實測於 `phase2p_sileo`）。

**本地測試裝置已實機運行 iOS 18.7.11（`phase2p_sileo` 已刷入 `boot_a`），驗證真雙卡 5G NSA 數據上網與雙向 VoLTE 通話（雙喇叭免提 `0x0029`、聽筒 ↔ 免提即時切換、重複靜音 ↔ 解靜音）、64 GiB 儲存容量回報（`phase2m_storage`，設定頁顯示 `69 GB`）、2.4 GHz 與 5 GHz Wi-Fi（`NTM_TW220` BDF）、6.5 小時夜間休眠喚醒零跌線（`run10` 量測）、機上離線 IPA 安裝器（`MarbleInstaller v1.2`），以及 Procursus rootless（`/var/jb`）+ Sileo 2.5.1 GUI 裝套件（經本機 Unix socket daemon `marble-aptd` 實測裝入 `nano 7.2`）。SIM 1 通話測試、SMS 實測、來電快接競爭條件（`mvSent`）、`marble-aptd` 開機自啟與 Phase 2／5 GHz 長測仍待驗證。** 下表只採用我們 12 月 16 至 21 日的本地實機紀錄（`v83` 至 `phase2p_sileo`）。FoXLinne 僅列為原始碼的上游來源，不作為下表的測試依據。本地候選版本的結果不代表已在此公開 fork 的全新建置中單獨重現。

## 裝置功能狀態

| 功能 | 狀態 | 已觀察到的結果 | 限制與待驗證項目 |
| --- | --- | --- | --- |
| 開機與儲存 | 已修復；顯示 64 GiB（`phase2m_storage`／`phase2p_sileo`） | 已還原 `marble-storage-capacity.patch`、`_marble_storage_capacity` 及 `Data` 優先掛載順序（`disk0`/`disk1s1`）；`df -h` 回報 `64Gi`，iOS 設定頁正常顯示正數容量（`5.04 GB / 69 GB`）。 | 不宣稱已驗證分割區遷移或跨多日反覆冷開機長測。 |
| 螢幕顯示 | 已實機觀察；已補 20:9 模式 | 第 6 輪已顯示鎖定畫面與主畫面（`1080 × 2400`）；TestUFO 瀏覽器回報 120 Hz。`MarbleScanout.cpp` 補加 20:9 直接縮放模式（`1125 × 2500`、`960 × 2133`），`run12` 已通過 6.5 小時夜間喚醒驗證。 | 120 Hz 是瀏覽器測試讀值，未獨立量測面板，也不代表可持續維持 120 Hz。完整亮度範圍尚未驗證。 |
| 觸控、鍵盤與實體按鍵 | 基本觸控與鍵盤可用 | 控制中心可點按，鍵盤輸入正常；`MarblePhoneUI.m`（`dfbf2c95`）加入聽寫可用性回呼節流以減少打字卡頓。 | 尚無完整手勢與實體按鍵的驗收紀錄。 |
| GPU 與系統介面 | 部分觀察；已收錄渲染修補檔 | 裝置可渲染鎖定畫面、主畫面與 Safari 等介面。`patches/nativemetal/` 已收錄 3 份 NativeMetal 渲染修復 backport patch（IOSurface 呈現／程式識別、indirect texture heap、無協定 metallib 路徑），`MarbleMetal.c` 亦加入可選 overlay `ENOENT` 容錯。 | 尚未在此公開 fork 的全新建置上驗證持續遊戲與長時間繪圖效能。 |
| 影片播放 | 尚未驗證 | 本表未確認本地影片播放結果。 | 編解碼格式、解析度與掉幀情況尚未驗證。 |
| Wi-Fi 與 AirDrop | 2.4 GHz 與 5 GHz 可用（`run13`／`phase2`） | 已實機確認 2.4 GHz 與 5 GHz Wi-Fi 皆可用（改用上游 `LITE`-native `NTM_TW220` BDF 後，維護者已確認 5 GHz 可連網；掃描 55–61 個 AP 涵蓋 12–13 頻道含 DFS，最強 `-39` 至 `-41 dBm`），並於 `nw_cfg80211_control.c` 跳過 6 GHz 泛掃、`MarbleWifiNet.cpp` 改用動態 2.4/5 GHz + DFS 52–144 頻道表、停用 `org.unixnu.marblediag`（30 秒 jetsam 重啟迴圈），以及提供純 Wi-Fi 公鑰 SSH。 | 5 GHz 持續吞吐量與長時間穩定性仍待測；`NTM_TW220` 在 2.4 GHz 近距離讀數較 `orig18` 低約 17 dB（`-27` 至 `-28 dBm`）。原廠 Android `bd_m16tgfgl.elf` 會令 `LITE` 版 `amss.bin` 觸發 `MHI_CB_EE_RDDM`。AirDrop 尚未驗證。 |
| 藍牙 | 部分可用；已收錄發佈與關機修復 | 第 6 輪確認藍牙可開關並搜尋到附近主機；`dfbf2c95` 補上 `MarbleBluetoothRadio` IOService 發佈與非阻塞關機修復。 | 與該主機配對失敗；音訊與配件相容性尚未驗證。 |
| USB 與除錯 | 已觀察到除錯連線 | 本地測試流程曾成功擷取裝置除錯紀錄。 | 不宣稱已驗證一般 iOS USB 配對、熱插拔恢復或鎖定畫面下的行為。 |
| 揚聲器與觸覺回饋 | 上下揚聲器皆有聲，音量偏低 | 維護者實際聆聽，確認上方與下方揚聲器均可出聲，但音量偏低。 | 尚未驗證鎖定畫面後的播放與實體觸覺回饋。 |
| 行動通訊與 SIM | 5G 數據與雙向 VoLTE 通話、路線與靜音皆可用（`phase2l_mute_fix`） | `run12`–`phase2l_mute_fix` 已讓兩張實體 USIM 同時註冊 LTE／5G NSA（`-90 dBm`）、顯示雙營運商名稱，並確認關閉 Wi-Fi 可透過 5G 瀏覽網頁。`phase2l_mute_fix` 已由 `boot_a` 冷開機並確認雙卡 IMS PDN（`reg=2, ready=1, mtu=1500`）、`MarbleCodecDevice`（22H384 `IOAudio2Device` 197/197 vtable 吻合，`ioa2=6`）、4 組語音電源軌、`LPASS` 與 `Forte` DSP（`MVOICE01`）。實機通話已驗證響亮無回音雙喇叭免提（`0x0029`、AW88263 `0x34+0x35`、`GPIO 52 = 0`）、`Receiver` HAL 裝置（`prec`）搭配 `MarbleUiPolicy.c` 的 7 個 offline stub 改為僅在 `marble-modem != 1` 時啟用、聽筒 ↔ 免提切換（連續 34 次，`err=0`），以及透過 `AVSystemController_UplinkMuteAttribute` 經 `write(/dev/marble-speaker)` 橋接並加 `!link[23]` 限制 `micHpf(settled=true)` 單次執行的重複靜音 ↔ 解靜音（3 輪，`mSw=6`，修復 `SwrChanges::changed[24]` 溢位卡死）。 | SIM 1 通話與雙卡 DDS 切換、SMS 實際收發、來電快接競爭條件（`mvSent`）、藍牙 HFP／SCO、移除 8 KiB RAM 除錯環（精簡 500 ms `hal_final` 版 A/B 實測曾令 `MobilePhone` 退出）及 Phase 2 過夜休眠長測仍待驗證。 |
| 電池、充電與睡眠 | 已驗證 6.5 小時夜間喚醒 | 6.5 小時過夜監控紀錄 `391/391` 次取樣皆無基帶掉線且可正常亮屏喚醒；唯讀檢查可讀取電量、電壓、電流、溫度與 USB 供電。 | 完整充電曲線、快充與熱插拔行為尚未驗證。 |
| App 安裝與 rootless `/var/jb` | AppSync 22H384 + `MarbleInstaller v1.2` + Sileo 2.5.1 可用 | 機上 `unixnu-appinst` 與離線安裝器 `MarbleInstaller v1.2`（多選排隊、已裝 App 清單與卸載、自動刷新圖示快取、完整錯誤鏈提示）已實測安裝 `SimpMusic 2.8.0` 與 `LiveContainer`。Procursus `/var/jb`、`apt-get update`（`rc=0`）及 Sileo 2.5.1 GUI 裝套件（配合 `mac_vfs.c` + `mac_file.c` + `appsync_trust.inc` 及 `marble-aptd` Unix socket daemon 繞過 `/private/var` 的 `MNT_NOSUID`）已實測裝入 `libmagic1 5.45` 與 `nano 7.2`。 | 不支援加密 App Store／FairPlay IPA、Apple ID 登入及 TrollStore（iOS 18 不支援）。`/Library/LaunchDaemons` 唯讀，`marble-aptd` 冷開機自啟仍待補齊。 |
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
