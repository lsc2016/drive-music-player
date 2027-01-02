# Drive Music — Claude Code 작업 지침

구글 드라이브를 파일 저장소로 쓰는 음악 플레이어 웹앱. 맥 브라우저와 휴대폰 브라우저 둘 다에서 씀.

## 진행.md
- 대화 시작하면 진행.md부터 읽어라.
- 무언가를 정하면 진행.md의 "정한 것"에 한 줄 보태라.
- 작업이 일단락되면 "지금 상태"와 "다음 할 일"을 고쳐라.

## 구조 (파일 3개가 전부, 빌드 도구 없음)
- `index.html` — 화면과 스타일(CSS는 이 파일 안에 있음). 홈 화면 앱은 `viewport-fit=cover`+`black-translucent`라 화면이 시계·노치 줄 밑까지 깔림 → 맨 위 `header`는 `--safe-t`(env safe-area-inset-top)만큼, 아래 고정 것들은 `--safe-b`만큼 띄움. 위·아래에 붙는 걸 새로 만들면 이 두 값을 꼭 더할 것. 화면 3개: 로그인 `#s-login`, 폴더 고르기 `#s-folder`, 재생목록 `#s-tracks`(오프라인 목록도 이 화면) + 하위 화면 `#s-pl`·`#s-tags`·`#s-dl`(받은 곡). `main` 맨 위 `#dl-progress`(받기 진행 한 줄). 하단 고정 플레이어 `#player`. 맨 위 오른쪽은 ⚙ `#btn-settings` 하나(설정 메뉴).
- `app.js` — 모든 동작. 즉시실행함수 하나 안에 섹션별로 나뉘어 있음: 로그인(토큰) → 드라이브 API → 폴더 화면 → 재생목록 화면 → 재생 순서 → 파일 받기 → 재생 제어 → Media Session → 이벤트 → 시작.
- `config.js` — 사용자가 손대는 설정 (`CLIENT_ID`, `DEFAULT_FOLDER_NAME` 기본 "Music", `INCLUDE_SUBFOLDERS`). 코드에서는 `window.APP_CONFIG`로 읽음.
- `icons/`(icon-32·180·192·512.png, 초록 정사각형 + 흰 음표) + `manifest.json` — "홈 화면에 추가"용 앱 아이콘·이름. `index.html` `<head>`에서 연결, 경로는 GitHub Pages 하위 경로 때문에 전부 상대경로. 아이콘을 바꾸면 PNG 네 개를 같이 다시 만들기(`sips`로 SVG→PNG).
- `sw.js` — **파일 3개 구조의 예외 하나**(2026-11-12): 인터넷 없이 앱을 열게 앱 껍데기(index.html·app.js·config.js·manifest.json·icons·jsmediatags CDN)를 담는 service worker. 이 앱 파일은 "인터넷 먼저, 안 되거나 3초(`WAIT_MS`) 매달리면 담아 둔 것"(빈 화면 방지, 시험 `tests/check_sw_wait.py`), CDN은 담아 둔 것 먼저. googleapis.com·accounts.google.com(열쇠가 든 주소)·Range(오디오)·blob: 은 절대 안 가로채고 안 담음. 등록은 app.js init에서 상대경로 `./sw.js`. 껍데기 목록을 바꾸면 `CACHE` 이름(지금 dm-shell-v3)을 올릴 것.
- k12 판 연결은 늘 `connectK12()`로 부름(`openK12()`를 바로 부르지 않음): 겹침 막기 + 못 닿으면 10초마다·앞으로 돌아올 때 저절로 다시. 쓰던 중에 끊기면 화면·듣던 곡을 그대로 두고 알림 줄만.
- `serve.sh` — 로컬 실행 (`python3 -m http.server 8000`). `README.md` — 사용자용 설치·사용 안내(구글 클라이언트 ID 발급 순서 포함).

## 동작 방식 (바꿀 때 알아둘 것)
- 로그인: Google Identity Services 토큰 클라이언트(`initTokenClient`), scope `drive.readonly`. 토큰은 1시간짜리라 `sessionStorage`에 두고, 만료·401이면 `prompt:""`로 조용히 재발급. 리디렉션 URI 없음 → 구글 콘솔에는 "승인된 JavaScript 원본"만 등록.
- 첫 화면: `afterLogin()` → 기억된 폴더(`dm:folder`)가 있으면 `openFolder(saved)`, 없으면 `openDefaultFolder()` = `findFolderByName(CFG.DEFAULT_FOLDER_NAME)`(기본 "Music") 한 번만(q `name = 'Music' or name = 'music' or name = 'MUSIC'` — 드라이브의 `=`가 대소문자를 가려서 흔한 표기를 한 요청에 다 물음, pageSize 5, 최근 수정 순, 받은 뒤 대소문자 무시로 다시 확인) → 있으면 `openFolder(hit, {fromDefault:true})`, 없을 때만 `showFolderPicker(msg)`. 폴더 고르기 화면은 열 때 아무것도 검색 안 함(`#folder-hint` 안내만). 찾기/Enter 때만 `searchFolders()` → `listFolders(query)`: 빈 칸이면 최근 수정 20개, 이름이면 `name contains` 50개 — 둘 다 `listPage()`(첫 페이지만). 끝까지 페이지 넘기는 `listAll()`은 음악 목록(`listAudioIn`)에만. 찾기를 연달아 누르면 `folderSeq`로 마지막 결과만.
- 지워진 폴더: `openFolder`가 음악 목록과 함께 `checkFolder(folder)`(GET /files/id, 404·403·휴지통이면 `e.gone`; `driveFetch` 오류엔 `err.status`가 붙음)를 부름 → gone이면 `dm:folder`·캐시 지우고 `openDefaultFolder()`부터 다시(기본 폴더에서 온 거면 반복 막으려 폴더 고르기로).
- 곡 목록 캐시: localStorage `dm:lib:<폴더ID>` = `[id, name, size, mimeType, folderName]` 배열(태그는 안 넣음 — 태그는 `dm:library`/library.md 쪽이라 겹치지 않음), 최근 5개 폴더만(`dm:libkeys`). `openFolder`가 캐시 있으면 `setLibrary(cached)`로 먼저 그리고(이때 `loadTagDb()`의 이 기기 복사본도 이미 들어와 있음), 드라이브 목록이 오면 `libChanged()`면 `refreshLibrary()`(듣던 곡·받아둔 파일 유지, 목록만 교체), 같으면 `attachTags()`+`renderLib()`. 그새 다른 폴더를 열면 `state.openSeq`로 늦은 결과 버림. 로그아웃하면 캐시와 기억된 폴더(`dm:folder`)를 지움 → 다음 로그인은 기본 폴더 찾기부터.
- 파일 목록: Drive v3 `files.list`, 폴더를 BFS로 돌며 `mimeType contains 'audio/'` 또는 확장자(`AUDIO_EXT`)로 거름. 폴더명→파일명 순 정렬(`Intl.Collator ko, numeric`).
- 재생: `<audio id="audio">` 하나(`el.audio`)만, `src`만 바꿔 끼움(new Audio·AudioContext 금지). **바로 듣기**: `fetchTrackUrl()`이 받지 않고 `streamUrl(id)` = `files/<ID>?alt=media&supportsAllDrives=true&access_token=<열쇠>`를 돌려줌(`<audio>`는 헤더를 못 붙여서 열쇠를 주소에). 이 주소는 store·console·화면 글에 절대 안 넣음(저장은 곡 ID만). **대체**: 바로 듣기 주소가 `loadedmetadata` 전에 오류(열쇠는 멀쩡, 이번 접속에서 바로 듣기가 한 번도 안 됨 `streamWorked`)면 `state.streamOff = true` → 이번 접속 동안 예전처럼 `alt=media` fetch → Blob(`state.blobUrls` 최근 6곡, `trimBlobs()`, `prefetchNext()`가 미리 받음), 하단 글씨·토스트 `FALLBACK_MSG` "…(대체됨)" + `console.warn`. 듣는 중 오류(열쇠 끝나 401)는 `error`의 `lost`(바로 듣기면 늘 lost) → `retryId` 한 번 `playCurrent(at)`(새 열쇠 주소, `seekOnMeta`로 길이 안 뒤 그 자리). 표지는 바로 듣기면 `loadArt()`가 `tagBlobOf()`(Range)로.
- 다음 곡 준비: 재생이 시작되면 `afterStart()` → `prefetchNext()`가 `state.nextReady = {id, pos, url, stream}`. 열쇠가 "지금 곡 남은 시간 + 다음 곡(모르면 `NEXT_GUESS` 10분)"보다 짧으면 화면이 앞일 때만 `requestToken("")`. `scheduleTokenRefresh()`가 앞에 있을 때 끝나기 5분 전(`TOKEN_EARLY`) 조용히 새 열쇠. `ended`·`next()`는 먼저 `playReady()` — 준비된 곡이 지금 순서의 다음(id·pos)이면 `el.audio.src = url` → `play()`를 기다림 없이, 화면·`saveQueue()`·잠금화면 정보는 그 뒤. 아니면 `playCurrent()`. `rebuildOrder`·`setQueue`·`playCurrent`가 `nextReady`를 버리고 `toggleShuffle`·`cycleRepeat`·`refreshLibrary`·visible 이 `renewNext()`로 다시.
- 잠금화면: 버튼은 `setupMediaSession()`(init에서 한 번), ▶ = `togglePlay("play")`(주소 없거나 열쇠 끝났으면 `stale` → 다시 걸기), ⏸ = `wantPlay` 끔. `updateMediaSession()`은 곡 정보만. `playbackState`는 play·pause 이벤트, `syncPosition()`이 `setPositionState`(try).
- 이어 듣기: `state.wantPlay`(playing에서 켬, ⏸·잠금화면 ⏸·`stopPlayback`·큐 끝에서 끔, 시스템 pause는 그대로). `saveResume()`이 5초마다·pause·hidden·pagehide 때 `dm:resume` = {folderId, id, at, playing}. visible·pageshow·`tokenLost` 때 `checkResume()` → 하단 `#btn-resume`(▶ 이어 듣기) → `resumeNow()`: 주소가 살아 있으면 `play()`만, 아니면 `togglePlay("play", at)`(await 없이 열쇠 요청 → `playCurrent(at)`). 다시 열면 `setLibrary`가 dm:resume을 보고 단추·▶가 그 초부터. 홈 화면 아이콘(standalone)일 때만 `#standalone-note` "사파리 탭으로…" 한 줄(✕ → `dm:standalonenote`). 시험 `python3 tests/check_background.py`.
- 기억: `localStorage` 키 `dm:folder`, `dm:last:<folderId>`, `dm:shuffle`, `dm:repeat`, `dm:lib:<folderId>`(곡 목록 캐시), `dm:resume`(듣던 곡 ID·초), `dm:standalonenote`, `dm:dl`(다 받은 곡 ID — 저장소가 지워졌는지 견줌), `dm:dlqueue`(받을 차례 곡 ID), `dm:dldel`(듣던 중이라 미뤄 둔 지우기). 로그아웃해도 `dm:dl*`·IndexedDB는 안 지움.
- 받아 두기(app.js "받아 두기" 섹션, "파일 받아오기" 앞): IndexedDB `drive-music-dl` 하나에 칸 둘 — `tracks`(keyPath id: `{id,name,size,mimeType,folderName,folderId,got,parts,done,at,tags}`), `chunks`(키 `[곡ID, 순번]` → Blob). `enqueueDl(tracks)` = 안 받은 곡만 → `dlFileInfo`(크기·종류 모르면 드라이브에 물음) → **자리 확인 먼저**(`dlSpaceLeft()` = storage.estimate, 크기 합×1.05 > 남은 자리면 `showNoSpace` 시트, 안 받음) → 곡 정보 put → `state.dlQueue` → `pumpDl()`. `askPersist()`가 처음 받기 때 `navigator.storage.persist()`(결과 `state.dlPersisted`). `pumpDl`은 하나만(`dlRunning`), 맨 앞 곡을 `fetchBytes(id, got, end)`(태그 읽기와 같은 Range 길) `DL_CHUNK` 3MB씩, 조각마다 `dlPutChunk`(조각+got 한 트랜잭션) → 끊겨도 got부터 이어 받기. 인터넷 없음·(열쇠 끝남 + 뒤에 있음/로그인 안 함)이면 쉼(`dlLine` 글로) → init·`online`·visible·`afterLogin`에서 다시. 실패는 `dlFail`(진행 줄 빨강·토스트·console.warn, 줄에 남김; 404·403만 뺌). 진행 한 줄 `#dl-progress`(main 맨 위, 모든 화면). 표시: `trackRow`의 `.dlmark`(`dlMark`: ↓ / %), 칩 `#btn-lib-dl`(`#lib-playbar` 안, 묶음 안에서만 보임)·`#btn-pl-dl`(`#s-pl` 머리) = `paintDlChip`("↓ 받기"/"✓ 받음"), 곡 ⋯ 메뉴 "↓ 받기 / 받기 멈추고 빼기 / 받은 곡 지우기". IndexedDB를 못 열면 `state.dlOk=false` → 단추 끄고 `DL_NO` "이 브라우저에선 받아 두기를 못 해요"(몰래 다른 방식 안 씀).
- 받은 곡 틀기: `fetchTrackUrl()` 첫 갈래 `if (isDl(id)) return dlUrlOf(t)` — 조각으로 Blob → `blob:` 주소, `state.dlUrls`(**`state.blobUrls`와 따로** → `trimBlobs`·`setLibrary`·`refreshLibrary`가 안 지움). 조각이 모자라면 `dlLost` → "사라짐", 인터넷 있으면 바로 듣기로 틀고 `state.dlGoneNote` → `afterStart`가 "받은 곡이 지워져 드라이브에서 틀어요". `prefetchNext`는 다음 곡이 받은 곡이면 열쇠 계산 없이 `nextReady = {…, dl: true}`, `playReady`는 `r.dl`이면 `state.dlUrls` 주소(await·fetch 없음 그대로). `togglePlay`·오디오 `error`는 받은 곡을 열쇠 문제로 안 봄(`isDl`·`dlSrc`). `loadArt`는 받은 곡 Blob에서 표지.
- 사라짐: `loadDl()`(init에서 한 번)이 `dm:dl`과 IndexedDB를 견줘 `state.dlGone` → 토스트 `DL_GONE_MSG` "받은 곡이 지워졌어요 — 다시 받기"(+`regainDl`) + `#s-dl` 맨 위 `#dl-gone`.
- 받은 곡 화면 `#s-dl`(⚙ → "받은 곡", 작은 글씨 `dlMenuSub()` = N곡 · 용량 · 안 지워짐/사파리가 지울 수 있음): 하위 화면(`show()`의 sub, 주소 `#dl`, ←·로고·popstate = `closeDlScreen()` → 곡 목록/오프라인 목록, 둘 다 없으면 폴더 고르기·로그인). `renderDl()`: 총 용량·남은 자리·지워질 수 있음 → `.plhead` [▶ 재생][⇄ 섞기] = `playDl()` → `setQueue({type:"offline"})`(하단 "♪ 받은 곡") → 곡 줄(크기·✕ `dlRemove`) → [전부 지우기] `confirmDlClear()`(빨간 ok.fn 안에서만 `dlClearAll()`). 듣는 중인 곡을 지우면 `dlPending`에 두고 오디오 `loadstart` 때 `flushDlPending()`이 저장소에서 지움.
- 오프라인: init에서 `navigator.onLine === false` 또는 구글 스크립트 onerror(`window.dmGsiFailed`, 이벤트 `dm-gsi-failed`)인데 받은 곡이 있으면 `startOffline("net")` — `#s-tracks` 그대로, `state.folder = null`, `state.offline = true`, 보관함 = 받은 곡(`dlTrackOf`, 태그는 tagDb 사본 → 받을 때 사본, `keepTags`), 플레이리스트는 localStorage 사본에서 받은 곡만(`plItemsToTracks` 필터), `#offline-note` "인터넷이 없어요 — 받은 곡만 보여요". 받은 곡이 없으면 로그인 화면에 "인터넷이 없어요. 받아 둔 곡이 없어서 틀 게 없어요". 로그인 화면 `#btn-login-dl` "받아 둔 곡 N곡 듣기 (로그인 없이)" → `startOffline("nologin")`. 쓰다가 `offline` 이벤트 → `goOffline()`(`state.onlineLib`에 감추고 `refreshLibrary(받은 곡만)`, 큐에서도 안 받은 곡 뺌), `online` → `goOnline()`(되돌림; 오프라인으로 시작했으면 구글 창 안 띄우고 `#btn-offline-login` [로그인] → `loginFromOffline()`, 구글 스크립트가 없으면 새로 열기). 오프라인에선 드라이브에 쓰는 일을 막음: `offlineBlock()`(태그 고치기·합치기·이름 바꾸기·되돌리기·다시 읽기·태그 목록 편집·플레이리스트 만들기/담기/빼기/이름/삭제/편집·♥). 로고는 오프라인 목록에서도 맨 위로(`goHome`이 `state.folder` 없다고 막지 않음). 시험 `python3 tests/check_offline.py`.
- 섞기는 `state.order`(인덱스 배열)만 섞고 `state.tracks`는 그대로 둠. 현재 곡 위치는 `state.pos`(order 기준).
- 곡 출처 두 가지: `state.library`(폴더 전체 곡)와 `state.playlists`. 실제 재생 큐는 `state.tracks` + `state.source`(`{type:"library"}` 또는 `{type:"playlist", name}`)이고, `setQueue()`로 바꿈. 폴더 새로고침은 라이브러리만 갈고 플레이리스트 재생 중이면 큐를 건드리지 않음.
- 플레이리스트 저장: 드라이브 루트의 `drive-music-playlists.md`(상수 `PL_FILE`). `serializePlaylists`/`parsePlaylists`가 `## 이름` + `- 제목 | 파일ID | 폴더` 형식을 읽고 씀. 바꾸면 `savePlaylists()` → localStorage 즉시 + 1.2초 뒤 `flushPlaylists()`로 드라이브 업로드(처음엔 multipart 생성, 이후 PATCH media). 이 때문에 scope에 `drive.file` 추가됨. `즐겨찾기`(상수 `FAV`)는 ♥ 버튼용 기본 플레이리스트.
- 화면: 재생목록 화면 맨 위 칩 줄 `#lib-kinds`가 유일한 메뉴 — `[곡][아티스트][앨범][작곡가][장르][언어] | [플레이리스트]`(`.kinds-sep` 세로 구분선, `data-kind="playlists"`). 예전 큰 탭 두 개(`.tabs`)는 없앰. 칩 줄은 `#view-lib`/`#view-pl` 바깥(위)에 있고, 플레이리스트 칩 → `showTab("pl")`(`#view-pl`: 목록 + 새로 만들기 칸, 검색·재생/섞기 줄은 `#view-lib` 안이라 안 보임), 다른 칩 → `showTab("lib")` + `setLibView(kind)`(플레이리스트에서 같은 분류 칩을 누르면 보던 자리 그대로). `showTab()` 이름·호출은 그대로이고 마지막 것은 localStorage `dm:tab`("lib"/"pl")으로 기억 → `openFolder`가 그걸로 시작. 켜진 칩은 `markKindChips()`(플레이리스트를 보는 중이면 그 칩, 아니면 `state.libView.kind`). 플레이리스트 상세는 별도 화면 `#s-pl`(뒤로 버튼으로 복귀), 담기는 바텀시트 `#sheet`. 곡 한 줄은 `trackRow()`가 공통으로 만듦.
- 로고 = 첫 화면 버튼: `header h1` 안 `#btn-home`(svg 로고 + "Drive Music", 눌리는 곳은 그 둘만, `#hdr-sub`는 버튼 밖 옆에서 말줄임) → `goHome()`. 시트 닫고 → 로그인 화면·`state.folder` 없음이면 아무것도 안 함, `#s-pl`이면 `closePlaylist()`, `#s-tags`면 `closeTagEditor()`, 이미 `#s-tracks`면 `mainEl` 맨 위로만, 폴더 고르기면 `state.libFor`(지금 `state.library`가 어느 폴더 것인지, `setLibrary`가 적음)가 같을 때 드라이브 요청 없이 `show(el.sTracks)`+`showTab(dm:tab)`+`renderLib()`, 다르면 `openFolder(state.folder)`. 재생·큐·섞기는 안 건드림.
- 보관함 분류: 칩 줄 `#lib-kinds`의 앞쪽 칩(곡 | 아티스트 | 앨범 | 작곡가 | 장르 | 언어, 가로 스크롤). `state.libView = {kind, group}`(kind "songs"|"artist"|"album"|"composer"|"genre"|"language", group은 묶음 key) → localStorage `dm:libview`로 기억. `renderLib()`가 분류에 맞춰 그림: "songs"면 `renderTracks()`(예전 목록 그대로, `#track-list`), 나머지는 `#lib-groups` 안 `#group-list`에 `renderGroupNames()`(이름 목록) 또는 `renderGroupDetail()`(그 묶음의 곡, `#group-head`의 ‹ 로 복귀). 묶기는 `buildGroups(kind)`/`groupKey()` — 분류별 이름·단위는 `KINDS`. 앨범 key는 `앨범\u0001앨범아티스트`(같은 이름 다른 앨범 구분), 두 번째 줄은 앨범아티스트 → 아티스트가 하나면 그 이름 → 여럿이면 "여러 아티스트". 태그가 빈 곡(`untagged()`: 아티스트 없음 + 제목=파일명 + 앨범=폴더명)은 key "" → "알 수 없는 …"으로 맨 아래. 정렬 `libColl`(ko, numeric), 앨범 안은 `byTrack`, 나머지는 앨범→트랙. 곡·▶·재생을 누르면 `playGroup()` → `setQueue({type:"group", kind, key, name}, tracks)`, 하단 작은 글씨 "♪ 이름"(아티스트 묶음이면 아티스트 이름 생략). 태그 읽기가 끝나면 분류 화면 다시 그림.
- 검색: 보관함 칩일 때 `#lib-q`. "곡"에선 `renderTracks()`가 `matchTrack()`(제목(태그·파일명)·아티스트·앨범·폴더명, 공백·대소문자 무시)로 거름, 이름 목록에선 이름, 묶음 안에선 `matchTrack()`. 보기만 거르고 재생 큐(`state.tracks`)는 전체 곡 그대로 — 번호·`playIndex(i)`도 전체 곡 기준. 다른 폴더로 가면 검색어 비움(새로고침은 유지).

- 태그: CDN의 jsmediatags 3.9.5(`index.html`에 `<script src>` 한 줄, integrity 있음 — 버전 바꾸면 해시도 같이)로 읽음. `state.library` 각 곡에 `tags: {title, artist, album, albumArtist, composer, genre, track, year, hasArt}`. 화면 제목은 `dispTitle(t)`, 부제는 `tagSub(t)`("아티스트 · 앨범", 앨범이 폴더명뿐이면 생략) 없으면 파일 크기. 태그 없거나 못 읽으면 `fallbackTags()` = 파일명·폴더명.
- 태그 읽기는 파일 일부만 받음: `remoteFile(t).getAt(위치, 길이, exact)`가 Range 요청(`driveFetch`에 `Range` 헤더)으로 조각을 받아 이어 붙임. `tagBlobOf()`가 형식별로 태그 부분만 Blob으로 만듦 — mp3는 ID3v2 머리의 길이만큼(없으면 끝 128바이트 ID3v1), flac은 메타데이터 블록 끝까지(작곡가·앨범아티스트·연도는 jsmediatags가 안 줘서 `flacComments()`로 직접), m4a는 맨 위 `ftyp`+`moov`만 이어 붙인 작은 파일(moov가 끝에 있어도 그 자리만 받음). 첫 요청은 m4a·flac 1MB, 그 외 128KB. 옛 한국 mp3의 EUC-KR 태그는 `fixKo()`로 다시 풂. `scanTags(all)`가 동시에 `TAG_WORKERS`(4)곡씩, `state.scanId`로 폴더 바뀌면 멈춤. 진행은 `#tag-progress`.
- 보관함 저장: 드라이브 루트 `drive-music-library.md`(상수 `LIB_FILE`). 한 줄 `- 파일ID | 제목 | 아티스트 | 앨범 | 앨범아티스트 | 작곡가 | 장르 | 트랙 | 연도 | 폴더`(`serializeLibrary`/`parseLibrary`, 모든 폴더 곡이 한 파일에). `state.tagDb`(Map, 파일ID→{tags, folderName})가 내용. 폴더 열 때 `loadTagDb()` 먼저(한 번만) → 보관함에 없는 곡만 `scanTags()`. 25곡마다·끝날 때 `flushLibrary()`(겹치지 않게 `libSaving`), 업로드는 플레이리스트와 같이 `uploadMd()`(처음 multipart, 이후 PATCH). localStorage `dm:library`에도 복사.
- 표지: 저장 안 함. `hasArt`도 파일엔 없어서 보관함에서 읽은 곡은 `null`(모름). 재생할 때 `loadArt()`가 받아둔 Blob을 jsmediatags로 다시 읽어 `state.arts`(최근 12곡 objectURL)에 → `#np-art-img`, Media Session artwork(없으면 `icons/icon-512.png`).
- 상단 ⚙ 설정 메뉴: header 오른쪽 아이콘은 `#btn-settings`(톱니) 하나뿐(예전 폴더·새로고침·로그아웃 아이콘 셋을 모음). 로그인한 뒤 곡 목록·폴더 고르기 화면에서만 보임(`show()`: `!signedIn || sub`면 숨김). 누르면 `openSettingsMenu()`(`openLibMenu()` 옆) → `#msheet`에 `menuRow` 네 줄: 폴더 바꾸기(작은 글씨 지금 폴더) `showFolderPicker()` / 새로고침 `openFolder(state.folder)`(새 곡만) / 태그 전부 다시 읽기 `retagAll()`(고친 곡이 있으면 confirm으로 버릴지 물음 → `openFolder(folder, { retag: true, dropEdits })`) / 로그아웃(`menuRow`의 다섯째 인자 danger = 빨간 글씨). 새로고침 두 줄은 `#s-tracks`+`state.folder`일 때만, 아니면 `off`. 로그아웃 줄 → `confirmLogout()`(같은 `#msheet`, `ok: {label:"로그아웃", danger:true}` 빨간 버튼) → 그 ok.fn 안에서만 `logout()`. **`logout`을 클릭에 바로 붙이지 말 것.** 시험 `python3 tests/check_settings_menu.py`.
- 태그 고치기(음악 파일은 절대 안 건드림, `state.tagDb` → library.md만): **edited 규칙** — 앱에서 고친 곡은 tagDb 칸에 `edited: true`, library.md 줄 끝에 ` | edited`(11번째 칸). `scanTags(all, dropEdits)`는 edited 곡을 건너뜀(all이어도). `dropEdits`(= "고친 태그도 버릴까요?" 확인)일 때만 다시 읽어 edited를 지움. 읽는 도중 고친 곡도 덮지 않음. edited 곡은 `untagged()`가 false(알 수 없음으로 안 묶음). 고칠 땐 `ensureEntry(t)`(아직 안 읽은 곡이면 칸 만듦) → 값 바꾸고 → `afterLibEdit()`(= `saveLibrary()` 1.2초 뒤 `flushLibrary()` + 분류·플레이리스트·하단 플레이어 다시 그림).
- 묶음 합치기/이름 바꾸기: 이름 목록 `#btn-group-edit`(편집) → `state.groupEditing`, 체크는 `state.groupChecked`(key), 2개 이상이면 `#btn-merge` → `openMerge(groups)`. 마우스(`canDrag`: hover+fine pointer)면 편집 아닐 때 줄 HTML5 drag&drop → 놓은 줄이 기본 선택. 편집 중 ✎·길게 누르기 → `openRename(g)`. 둘 다 `retagGroups(kind, groups, name, albumArtist)` — 앨범은 앨범아티스트도 고른 묶음 것으로 맞춤, 듣던 묶음이면 `state.source` 이름도 갱신.
- 곡 ⋯(`trackRow`의 `onMore`) → `openTrackMenu()` → `openTagForm()`(`TAG_FIELDS`, `<datalist id="dl-artist|album|genre|composer">`는 `fillDatalists()`가 tagDb 값으로 채움).
- 되돌리기: 고치기·전부 다시 읽기 직전 `rememberUndo(label)`가 library.md 전체 텍스트를 localStorage `dm:libundo`에 한 벌(한 단계만). `undoLast()`가 그걸 `parseLibrary`해서 tagDb 통째로 갈고 저장. 토스트 버튼(`toast(msg, {label, fn})`, 5초)·보관함 머리 ⋯(`openLibMenu()`)에서 부름.
- 언어 태그: `tags.language`, 값은 `LANGS`(한국어·중국어·영어·일본어·기타) 다섯 개만. `detectLang(title, artist)`가 글자 모양으로 짐작(한글 → 가나 → 한자 → 로마자 → 기타 순). 태그 읽을 때(`pickTags`·`fallbackTags`) 채우고, 언어 칸 없는 예전 보관함 줄은 `attachTags()`가 열 때 채워 저장. 곡 태그 편집 폼에선 `<select>`, 제목·아티스트를 고치면 직접 고르기 전까지 따라 바뀜. 이름 바꾸기도 select, 합치기 창에 "새 이름" 없음. 보관함 분류(`KINDS.language`)는 LANGS 순서로 정렬.
- library.md 줄 모양: `- 파일ID | 제목 | 아티스트 | 앨범 | 앨범아티스트 | 작곡가 | 장르 | 트랙 | 연도 | 폴더 | 언어 [| edited]`. `parseLibrary`는 끝의 edited → 언어(LANGS 값 또는 빈칸, 칸이 10개 이상일 때만) 순으로 떼어냄 — 언어 칸 없는 예전 줄도 그대로 읽힘.
- 태그 목록 편집 화면 `#s-tags`(보관함 ⋯ 메뉴 → `openTagEditor()`, 헤더 ← 는 `closeTagEditor()`): `#tag-kinds`로 종류 고름(`dm:tagedkind` 기억), `renderTagEditor()`가 `buildGroups(kind)` 값 목록. 줄마다 ✎(`openRename`)와 ≡(`.grip`). 끌기는 HTML5 drag가 아니라 pointer 이벤트(`startTagDrag`: setPointerCapture, 떠다니는 복사본 `.dragghost`, `elementFromPoint`로 아래 줄 찾기, 끝 근처면 `mainEl` 자동 스크롤) — 손가락·마우스 둘 다. 놓으면 `openDropMerge(src, dst)`: 남길 이름 둘 중 고르기, "N곡 바뀜" 표시 → `retagGroups(kind, [바뀌는 쪽만], 이름)`라 실제로 바뀐 곡에만 edited가 붙음. 고친 뒤 `afterLibEdit()`가 이 화면도 다시 그림.
- 목록 전체 재생: 보관함의 `#lib-playbar`(`.plhead` 칩 두 개, 플레이리스트 상세 재생/섞어서와 같은 모양) 하나를 `placePlaybar()`가 목록 바로 위로 옮겨 씀(곡이면 `#track-list` 위, 분류면 `#group-list` 위 = 묶음 안이면 `#group-head` 아래). `visibleList()`가 지금 보이는 목록과 출처를 만듦: 곡 → `{type:"library"}`(검색 중이면 걸러진 곡), 이름 목록 → 보이는 묶음들 곡을 이어 붙여 `{type:"view", name:"아티스트: 전체"}`, 묶음 안 → `{type:"group", …}`, 검색 글자가 있으면 어디서든 `{type:"view", name:"검색: …"}`. `playVisible(shuffle)` = `setShuffle()`(하단 섞기 아이콘까지 맞춤) → `setQueue()` → 처음부터. 묶음 머리의 예전 `#btn-group-play`는 숨김. 하단 작은 글씨는 `showNowPlayingText()`가 "♪ 전체 곡 / 아티스트: 10cm / 검색: 사랑 / 플레이리스트 이름".
- 큐 기억: `setQueue`·섞기·재생 때 `saveQueue()` → localStorage `dm:queue` = {folderId, source, ids, order}. 폴더를 처음 열 때(`setLibrary`, 아직 큐 없음) `restoreQueue()`가 같은 폴더면 출처·곡·섞인 순서(섞기 설정이 그때와 같을 때만)를 되살리고 `dm:last:<폴더>` 곡에 맞춤 → 하단 ▶가 그 큐를 이어 틂. 다른 폴더 곡(플레이리스트)은 `otherFolderTrack()`이 tagDb로 만듦. 로그아웃하면 지움.
- 바텀시트 두 개: `#sheet`(플레이리스트 담기, 예전 그대로), `#msheet`(만능: `openMSheet({title, sub, body, ok})` — 메뉴·합치기·이름 바꾸기·태그 편집·다음 곡).
- 다음 곡 시트: 하단 플레이어 `.np .meta`·`#np-art` 클릭(♥는 `.meta` 밖) → `openQueueSheet()`(`currentTrack()` 없으면 안 엶) → `#msheet`. 내용은 `queueSheetContent()`: 맨 위 지금 곡(`playing`, 번호 ▶), 그 아래 `state.order`의 `state.pos+1`~끝, `repeat === "all"`이면 `.qnote` "처음부터 다시" 뒤 0~pos-1. 끔+마지막이면 "마지막 곡이에요", 한 곡 반복이면 부제에 표시. `QUEUE_MAX`(100)곡까지만, 나머지는 "외 N곡". 줄을 누르면 `state.pos = p` → `playCurrent()`(큐는 그대로). 열림은 `state.queueOpen`(`openMSheet`·`closeMSheet`가 끔) → `showNowPlayingText()`·`toggleShuffle()`·`cycleRepeat()`가 `renderQueueSheet()`로 다시 그림. 출처 글은 `sourceName()`(하단 "♪ …"와 공용). 재생/섞기 칩은 안 둠(원칙 예외, 지금 큐 그 자체라). 시험 `python3 tests/check_queue_sheet.py`.

## 작업 원칙
- 지우고 새로 만들지 말고 있는 것에 더하고 보완하기. 파일 3개 구조와 "설정은 config.js 한 곳" 원칙 유지.
- **모든 목록 화면은 머리(제목 줄 바로 아래)에 [▶ 재생](초록) [⇄ 섞기](회색) 칩을 둔다** — 누르면 "지금 보이는 그 목록"(검색으로 걸렀으면 결과만)이 큐가 됨. 새 목록 화면을 만들면 같은 모양·같은 자리로.
- 화면의 개념을 흐리지 않기: 주(主)는 "곡 목록 + 하단 플레이어", 폴더 바꾸기·새로고침·로그아웃은 상단 ⚙ 메뉴(부가 기능).
- 설명은 쉬운 말로. 전문 용어가 필요하면 생김새나 비유로 풀어서.
- 새 기능 넣으면 README의 "쓰는 법"·"자주 나오는 문제"도 맞춰 고치기.
- 검증: `node --check app.js` 후 `./serve.sh`로 열어 폰 너비(390px)에서도 깨지지 않는지 보기.

## 다음에 할 만한 것
- 진행.md의 "다음 할 일"에 모아 둠.

## 고치는 규칙 (덧붙임)
- 사람이 승인하기 전에 데이터 파일·설정 파일(`config.js`, 드라이브의 `drive-music-playlists.md`·`drive-music-library.md`)을 지우거나 덮어쓰지 않기.
- 삭제 명령(rm -rf 등)은 쓰지 않기.
- 어느 화면에서든 첫 화면으로 돌아갈 길(로고 `#btn-home` → `goHome()`)을 없애지 않기.

## 읽는 양 줄이기
`app.js` 는 2천 줄이 넘는다. 통째로 읽지 말고 `// ── 섹션 이름` 줄을 grep 해서 그 섹션만 읽어라 (`grep -n "^  // ──" app.js`).
| 이런 일이면 | 이것만 읽어라 |
|---|---|
| 로그인·토큰 | app.js "로그인" 섹션 |
| 드라이브 목록·폴더 찾기 | app.js "드라이브 API", "폴더 고르기 화면" |
| 분류 칩·묶음 | app.js "보관함 분류" |
| 태그 고치기·합치기·되돌리기 | app.js "보관함 고치기", "태그 목록 편집 화면" |
| playlists.md / library.md 저장 | app.js "플레이리스트: 드라이브의 .md", "보관함: 곡 태그를" |
| 태그 읽기(Range) | app.js "음악 태그 읽기" |
| 재생·다음 곡·잠금화면 | app.js "파일 받아오기", "재생 제어", "Media Session" |
| 받아 두기·받은 곡 화면·오프라인 | app.js "받아 두기", "오프라인", `sw.js` |
| 화면 모양·CSS | `index.html` (해당 `#아이디` 로 grep) |
| 설정값 | `config.js` |

열지 말 것: `icons/*.png` (그림).

## 폴더 지도 (위 "구조"에 없는 것만)
- `tests/check_queue_sheet.py`, `tests/check_settings_menu.py`, `tests/check_playback.py`, `tests/check_wayfinding.py`, `tests/check_background.py`, `tests/check_offline.py` — app.js·index.html(·sw.js) 글을 정규식으로 훑는 자동 검사 (브라우저 없이).
- `진행.md` — 지금 상태·정한 것·다음 할 일.

## 다른 프로젝트와의 연결
- 없음 (다른 저장소에서 이 앱의 파일 이름을 찾지 못함).

## 저장소 밖
- 구글 드라이브의 `drive-music-playlists.md`, `drive-music-library.md` (앱이 만들고 고침), 음악 폴더(기본 "Music").
- 구글 클라우드 콘솔의 OAuth 클라이언트 설정("승인된 JavaScript 원본"에 쓰는 주소들).
- CDN: jsmediatags 3.9.5 (cdnjs), Google Identity Services (`accounts.google.com/gsi/client`).

## 모르는 것
- 실제로 올려 둔 주소(GitHub Pages 하위 경로)가 어디인지 — 확인 필요.
- 드라이브에 같은 이름의 .md 파일이 둘 이상 생겼을 때 어느 것을 읽는지 (`pageSize 1`, 순서 지정 없음) — 확인 필요.


## k12 판 구조와 동작 방식

`server/k12_server.py`는 표준 라이브러리로 음악 목록과 Range 파일을 제공한다. 서버가 index.html에 k12 meta를 삽입하면 같은 앱이 구글 로그인 없이 상대 API로 목록·음악을 읽고 플레이리스트와 태그는 `$MUSIC_ROOT/.드라이브뮤직/`의 .md 파일에 경로 ID로 저장한다. ETag는 파일 수정 시각이며 If-Match 충돌(409)에서는 서버 내용을 다시 읽는다. `server/k12_migrate.py`는 드라이브 사본을 기본 미리보기하고 `--do`로 옮긴다. 다운로드와 오프라인 재생은 기존 IndexedDB 경로를 공유한다.

k12 자료 읽기 실패는 곡 목록과 별도로 `#data-note`에 표시하고 [다시]로 실패한 자료만 읽는다.

## k12 저절로 받기
- `dm:autodl`은 기기별 자동 받기 플레이리스트 이름 배열, `dm:autodlnet`은 wifi(기본) 또는 any다. 와이파이를 모르면 기다리고 지금 받기로 시작한다.
- IndexedDB tracks의 `auto`는 자동으로 대기열에 넣은 곡을 표시한다. 끄면 다른 켜진 목록에 없는 미완료 자동 곡만 뺀다.
- `tests/check_autodl.py` — 자동 받기 연결과 네트워크·취소 검사.
