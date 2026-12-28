"""4개 언어 문구 사전. 문구 하나에 네 언어를 나란히 적어 빠진 번역이 바로 보이게 한다.
test_app.py가 모든 문구에 네 언어가 있는지 검사한다.

[생성형 AI 사용 공개]
- 번역과 대화 카드(주제·표현)는 생성형 AI(Anthropic Claude)로 미리 작성해 고정해 둔 것이다.
- 앱은 실행 중에 번역이나 문장을 새로 만들지 않는다. 원어민 검수는 거치지 않았다.
"""
LANG_FLAGS = {"ko": "kr", "zh": "cn", "en": "us", "ja": "jp"}
LANGS = {"ko": "한국어", "zh": "中文", "en": "English", "ja": "日本語"}


def _t(ko, zh, en, ja):
    return {"ko": ko, "zh": zh, "en": en, "ja": ja}


TEXT = {
    # 상단 바
    "brand_sub": _t("공강 글로벌", "空课全球", "Free-period friends", "空きコマ グローバル"),
    "lang_label": _t("언어", "语言", "Language", "言語"),
    "nav_home": _t("홈", "首页", "Home", "ホーム"),
    "nav_match": _t("매칭", "匹配", "Match", "マッチング"),
    "nav_appts": _t("내 약속", "我的预约", "My meetups", "予定"),
    "nav_cards": _t("대화카드", "对话卡", "Talk cards", "会話カード"),
    # 제목 영역
    "hero_badge": _t("자매대학 학생끼리, 공강 30분 교류 매칭", "姐妹院校学生的30分钟空课交流", "30-minute exchanges between sister universities", "姉妹校の学生同士、空きコマ30分の交流"),
    "hero_1": _t("공강 30분,", "空课30分钟，", "A 30-minute break,", "空きコマ30分、"),
    "hero_2": _t("세계 친구", "世界各地的朋友", "friends worldwide", "世界の友だち"),
    "hero_pre": _t("", "遇见", "meet ", ""),
    "hero_3": _t("와 만나요", "", "", "に会おう"),
    "hero_sub": _t("자매대학 학생끼리, 서로 가능한 30분을 바로 잡아주는 교류 매칭 서비스", "为姐妹院校的学生快速找到彼此都有空的30分钟", "Sister-university students find a 30-minute slot that works for both, right away", "姉妹校の学生同士が、お互いに空いている30分をすぐに見つけられる交流マッチング"),
    "chip_30": _t("30분 가벼운 만남", "轻松聊30分钟", "Easy 30-minute chats", "気軽な30分"),
    "chip_interest": _t("관심사로 찾는 친구", "按兴趣找朋友", "Matched by interests", "趣味でつながる"),
    "chip_tz": _t("시차 자동 계산", "自动换算时差", "Time zones handled", "時差を自動計算"),
    # 프로필
    "profile_title": _t("내 프로필", "我的资料", "My profile", "マイプロフィール"),
    "profile_sub": _t("매칭에 필요한 정보를 입력해요", "填写匹配所需的信息", "Tell us what we need to match you", "マッチングに必要な情報を入力"),
    "school": _t("학교", "学校", "University", "大学"),
    "school_ph": _t("학교 이름을 입력하세요", "请输入学校名称", "Enter your university", "大学名を入力"),
    "school_sample": _t("예시대학교", "示例大学", "Example University", "サンプル大学"),
    "interests": _t("관심사 태그", "兴趣标签", "Interests", "興味タグ"),
    "days": _t("가능 시간", "空闲时间", "Free time", "空き時間"),
    "start": _t("시작 시간", "开始时间", "Start", "開始時間"),
    "end": _t("종료 시간", "结束时间", "End", "終了時間"),
    "kst_note": _t("한국 시간(KST) 기준", "以韩国时间（KST）为准", "Korea time (KST)", "韓国時間（KST）基準"),
    "level": _t("언어 수준", "语言水平", "Language level", "語学レベル"),
    "find": _t("매칭 찾기", "寻找匹配", "Find matches", "マッチングを探す"),
    "privacy": _t("‘프로필 저장’을 누르기 전에는 저장하지 않아요", "点击“保存资料”之前不会保存", "Nothing is saved until you choose “Save profile”", "「プロフィールを保存」を押すまでは保存されません"),
    "verify": _t("학교 메일 인증", "学校邮箱验证", "Verify university email", "大学メール認証"),
    "verify_demo": _t("학교 메일 인증 (시연용)", "学校邮箱验证（演示）", "Verify university email (demo)", "大学メール認証（デモ）"),
    "verify_note": _t("학교 메일로 6자리 인증번호를 보내 드려요. 주소는 저장하지 않아요.", "我们会向你的学校邮箱发送6位验证码，不会保存地址。", "We'll send a 6-digit code to your university email. The address is not saved.", "大学のメールに6桁の認証番号を送ります。アドレスは保存されません。"),
    "verify_note_demo": _t("시연용이라 학교 메일 주소인지만 확인해요. 실제 메일을 보내지 않고, 주소도 저장하지 않아요.", "演示版只检查是否为学校邮箱地址，不会发送邮件，也不会保存地址。", "This demo only checks that it is a university address. No email is sent and the address is not saved.", "デモ版では大学のアドレスかどうかだけを確認します。メールは送信されず、アドレスも保存されません。"),
    "email": _t("학교 이메일", "学校邮箱", "University email", "大学のメール"),
    "verify_btn": _t("인증번호 받기", "获取验证码", "Send code", "認証番号を受け取る"),
    "verify_btn_demo": _t("학교 메일 확인하기", "检查学校邮箱", "Check address", "アドレスを確認する"),
    "verify_bad": _t("학교 메일 주소만 쓸 수 있어요. (예: .ac.kr, .edu)", "只能使用学校邮箱（例如 .ac.kr、.edu）。", "Use a university address (for example .ac.kr or .edu).", "大学のメールアドレスのみ使えます（例：.ac.kr、.edu）。"),
    "verify_wait": _t("지금은 인증번호를 더 보낼 수 없어요. 잠시 뒤 다시 시도해 주세요.", "暂时无法再发送验证码，请稍后再试。", "We can't send another code right now. Please try again later.", "今は認証番号を送信できません。しばらくしてからもう一度お試しください。"),
    "verify_fail": _t("메일을 보내지 못했어요. 잠시 뒤 다시 시도해 주세요.", "邮件发送失败，请稍后再试。", "The email could not be sent. Please try again later.", "メールを送信できませんでした。しばらくしてからもう一度お試しください。"),
    "verify_sent": _t("{to}(으)로 인증번호를 보냈어요. {n}분 안에 입력해 주세요. 안 보이면 스팸함도 확인해 주세요.", "验证码已发送至 {to}，请在{n}分钟内输入。如未收到，请查看垃圾邮件。", "We sent a code to {to}. Enter it within {n} minutes. Check your spam folder if you don't see it.", "{to} に認証番号を送りました。{n}分以内に入力してください。届かない場合は迷惑メールもご確認ください。"),
    "code": _t("인증번호 6자리", "6位验证码", "6-digit code", "6桁の認証番号"),
    "code_btn": _t("인증하기", "验证", "Verify", "認証する"),
    "code_again": _t("메일 주소 다시 입력", "重新输入邮箱", "Use another address", "アドレスを入力し直す"),
    "verify_wrong": _t("인증번호가 맞지 않아요.", "验证码不正确。", "That code is not correct.", "認証番号が正しくありません。"),
    "verify_expired": _t("인증번호를 더 쓸 수 없어요. 새로 받아 주세요.", "验证码已失效，请重新获取。", "That code can no longer be used. Please request a new one.", "この認証番号は使えなくなりました。もう一度受け取ってください。"),
    "verified": _t("학교 메일 인증 완료", "学校邮箱已验证", "University email verified", "大学メール認証済み"),
    "verified_demo": _t("학교 메일 주소 확인 (시연용)", "已检查学校邮箱地址（演示）", "University address checked (demo)", "大学アドレス確認済み（デモ）"),
    "mail_subject": _t("[GongGang Global] 인증번호", "[GongGang Global] 验证码", "[GongGang Global] Your code", "[GongGang Global] 認証番号"),
    "mail_body": _t("인증번호: {code}\n\n{n}분 안에 입력해 주세요. 요청한 적이 없다면 이 메일을 무시하세요.", "验证码：{code}\n\n请在{n}分钟内输入。如非本人操作，请忽略此邮件。", "Your code: {code}\n\nEnter it within {n} minutes. If you didn't request this, please ignore this email.", "認証番号：{code}\n\n{n}分以内に入力してください。心当たりがない場合は、このメールを無視してください。"),
    # 저장, PIN 로그인, 연락 방법, 개인정보 안내
    "login": _t("PIN 로그인", "PIN登录", "PIN login", "PINログイン"),
    "login_btn": _t("로그인", "登录", "Log in", "ログイン"),
    "logged_in": _t("{name}님, 반가워요", "欢迎，{name}", "Hi, {name}", "{name}さん、ようこそ"),
    "login_wrong": _t("닉네임이나 PIN이 맞지 않아요. 저장한 지 오래됐거나 서버가 초기화됐다면 새로 저장해 주세요.", "昵称或PIN不正确。如果保存已久或服务器已重置，请重新保存。", "That nickname or PIN is not correct. If it was saved long ago or the server was reset, please save a new profile.", "ニックネームかPINが正しくありません。保存から時間が経っている場合や、サーバーが初期化された場合は、もう一度保存してください。"),
    "login_locked": _t("PIN을 여러 번 틀려서 잠겼어요. 15분 뒤에 다시 시도해 주세요.", "PIN多次输入错误，已锁定。请15分钟后再试。", "Too many wrong PINs. Please try again in 15 minutes.", "PINを何度も間違えたためロックされました。15分後にもう一度お試しください。"),
    "nick": _t("닉네임", "昵称", "Nickname", "ニックネーム"),
    "nick_ph": _t("실명 대신 별명을 써 주세요", "请使用昵称，不要用真名", "Use a nickname, not your real name", "本名ではなくニックネームを"),
    "nick_bad": _t("닉네임은 2~20자의 글자, 숫자, 밑줄(_)만 쓸 수 있어요.", "昵称须为2~20个文字、数字或下划线（_）。", "Use 2–20 letters, numbers or underscores for the nickname.", "ニックネームは2～20文字の文字・数字・アンダーバー（_）にしてください。"),
    "nick_taken": _t("이미 쓰고 있는 닉네임이에요.", "该昵称已被使用。", "That nickname is already taken.", "そのニックネームはすでに使われています。"),
    "pin": _t("PIN 번호 (숫자 6자리)", "PIN码（6位数字）", "PIN (6 digits)", "PIN（数字6桁）"),
    "pin_again": _t("PIN 번호 다시 입력", "再次输入PIN码", "Repeat PIN", "PINをもう一度入力"),
    "pin_bad": _t("PIN은 숫자 6자리로 입력해 주세요.", "PIN须为6位数字。", "The PIN must be 6 digits.", "PINは数字6桁で入力してください。"),
    "pin_diff": _t("두 PIN 번호가 서로 달라요.", "两次输入的PIN不一致。", "The two PINs do not match.", "2つのPINが一致しません。"),
    "save_profile": _t("프로필 저장", "保存资料", "Save profile", "プロフィールを保存"),
    "save_note": _t("저장해 두면 다음에는 닉네임과 PIN으로 불러올 수 있어요. PIN은 다시 찾을 수 없으니 기억해 주세요. 시연 서버가 다시 시작되면 저장한 내용이 지워질 수 있어요.", "保存后，下次可用昵称和PIN读取。PIN无法找回，请牢记。演示服务器重启后，保存的内容可能会丢失。", "Next time, load it with your nickname and PIN. A PIN cannot be recovered, so please remember it. Saved data may be lost when the demo server restarts.", "保存すると、次回はニックネームとPINで呼び出せます。PINは再発行できないので覚えておいてください。デモサーバーの再起動で保存内容が消えることがあります。"),
    "consent": _t("만 16세 이상이며, 프로필 저장에 동의해요", "我已年满16周岁，并同意保存资料", "I am 16 or older and agree to my profile being saved", "16歳以上で、プロフィールの保存に同意します"),
    "consent_need": _t("저장하려면 동의가 필요해요.", "保存前需要您的同意。", "Please agree before saving.", "保存には同意が必要です。"),
    "consent_note": _t("항목: 닉네임, PIN(암호화한 값), 학교, 관심사, 가능 시간, 언어 수준, 메일 인증 여부 · 목적: 프로필 불러오기와 매칭 · 보관: 삭제할 때까지, 또는 {n}일 동안 쓰지 않을 때까지 · 미국 서버에 저장 · 동의하지 않아도 매칭은 쓸 수 있어요.", "项目：昵称、PIN（加密值）、学校、兴趣、空闲时间、语言水平、邮箱验证状态 · 目的：读取资料与匹配 · 保存期：直到删除，或连续{n}天未使用 · 存储于美国服务器 · 不同意也可以使用匹配功能。", "Data: nickname, PIN (hashed), university, interests, free time, language level, email verification status · Purpose: loading your profile and matching · Kept until you delete it or do not use it for {n} days · Stored on a server in the United States · You can use matching without agreeing.", "項目：ニックネーム、PIN（暗号化した値）、大学、興味、空き時間、語学レベル、メール認証の有無 · 目的：プロフィールの呼び出しとマッチング · 保存期間：削除するまで、または{n}日間使わないときまで · 米国のサーバーに保存 · 同意しなくてもマッチングは使えます。"),
    "save_btn": _t("동의하고 저장", "同意并保存", "Agree and save", "同意して保存"),
    "saved": _t("프로필을 저장했어요.", "资料已保存。", "Your profile is saved.", "プロフィールを保存しました。"),
    "save_changes": _t("변경 저장", "保存更改", "Save changes", "変更を保存"),
    "logout": _t("로그아웃", "退出登录", "Log out", "ログアウト"),
    "delete": _t("프로필 삭제", "删除资料", "Delete profile", "プロフィールを削除"),
    "delete_note": _t("저장한 프로필과 약속이 모두 지워지고 되돌릴 수 없어요.", "保存的资料和预约将全部删除，且无法恢复。", "This deletes your saved profile and meetups. It cannot be undone.", "保存したプロフィールと約束がすべて削除され、元に戻せません。"),
    "delete_btn": _t("모두 삭제", "全部删除", "Delete everything", "すべて削除"),
    "mode": _t("어떻게 만날까요?", "想以什么方式交流？", "How would you like to talk?", "どうやって話しますか？"),
    "mode_chat": _t("💬 채팅으로 연락", "💬 文字聊天", "💬 Chat", "💬 チャット"),
    "mode_video": _t("📹 화상으로 만나기", "📹 视频通话", "📹 Video call", "📹 ビデオ通話"),
    "tag_chat": _t("채팅", "文字聊天", "Chat", "チャット"),
    "tag_video": _t("화상", "视频", "Video", "ビデオ"),
    "wifi": _t("화상은 와이파이 환경에서 안정적으로 사용할 수 있어요.", "视频通话在Wi-Fi环境下更稳定。", "Video calls are most stable on Wi-Fi.", "ビデオ通話はWi-Fi環境で安定して利用できます。"),
    "priv_title": _t("개인정보 보호 안내", "个人信息保护说明", "Privacy notice", "個人情報保護のご案内"),
    "priv_items": _t("수집 항목: ‘프로필 저장’에 동의한 경우에만 닉네임, PIN(암호화한 값), 학교, 관심사, 가능 시간, 언어 수준, 메일 인증 여부를 저장합니다. 약속은 임의 번호로 저장합니다. 학교 메일 주소와 PIN 원문은 저장하지 않습니다.", "收集项目：仅在您同意“保存资料”时，保存昵称、PIN（加密值）、学校、兴趣、空闲时间、语言水平和邮箱验证状态。预约以随机编号保存。不保存学校邮箱地址和PIN原文。", "What we collect: only if you agree to save your profile, we store your nickname, PIN (hashed), university, interests, free time, language level and email verification status. Meetups are stored under a random ID. We do not store your email address or the PIN itself.", "収集項目：「プロフィールを保存」に同意した場合のみ、ニックネーム、PIN（暗号化した値）、大学、興味、空き時間、語学レベル、メール認証の有無を保存します。約束はランダムな番号で保存します。大学のメールアドレスとPINそのものは保存しません。"),
    "priv_use": _t("이용 목적: 프로필 불러오기, 매칭, 약속 관리에만 쓰며 광고나 판매에 쓰지 않습니다.", "使用目的：仅用于读取资料、匹配和管理预约，不用于广告或出售。", "Why: only to load your profile, match you and manage meetups. We do not use it for advertising or sell it.", "利用目的：プロフィールの呼び出し、マッチング、約束の管理にのみ使い、広告や販売には使いません。"),
    "priv_keep": _t("보관 기간: 직접 삭제할 때까지 보관하며, {n}일 동안 쓰지 않은 프로필은 삭제 대상이 됩니다.", "保存期限：保存至您自行删除为止；连续{n}天未使用的资料将被列为删除对象。", "How long: until you delete it. Profiles unused for {n} days are due for deletion.", "保存期間：ご自身で削除するまで保存し、{n}日間使われていないプロフィールは削除の対象になります。"),
    "priv_where": _t("저장 위치: 미국에 있는 Streamlit Community Cloud 서버에서 처리되므로 정보가 국외로 이전됩니다.", "存储地点：由位于美国的Streamlit Community Cloud服务器处理，因此信息会传输至境外。", "Where: data is processed on Streamlit Community Cloud servers in the United States, so it is transferred across borders.", "保存場所：米国にあるStreamlit Community Cloudのサーバーで処理されるため、情報は国外に移転されます。"),
    "priv_rights": _t("이용자 권리: 로그인한 뒤 언제든지 프로필을 확인, 수정, 삭제할 수 있습니다.", "用户权利：登录后可随时查看、修改或删除资料。", "Your rights: after logging in you can view, change or delete your profile at any time.", "利用者の権利：ログイン後、いつでもプロフィールの確認・修正・削除ができます。"),
    "priv_law": _t("참고한 법률: 국내 「개인정보 보호법」, 국외 EU GDPR, 일본·대만·태국·베트남·중국의 개인정보 보호 법률. 이 안내는 시연용 초안이며 법률 검토나 준수 인증을 받은 것이 아닙니다.", "参考法律：韩国《个人信息保护法》，以及欧盟GDPR和日本、台湾、泰国、越南、中国的个人信息保护法律。本说明为演示用草案，未经法律审查或合规认证。", "Laws considered: Korea's Personal Information Protection Act, the EU GDPR, and the data protection laws of Japan, Taiwan, Thailand, Vietnam and China. This notice is a draft for the demo and has not been legally reviewed or certified.", "参考にした法律：韓国の個人情報保護法、EUのGDPR、日本・台湾・タイ・ベトナム・中国の個人情報保護に関する法律。この案内はデモ用の草案で、法的な審査や認証は受けていません。"),
    "err_school": _t("학교 이름을 입력해 주세요.", "请输入学校名称。", "Enter your university.", "大学名を入力してください。"),
    "err_interests": _t("관심사를 하나 이상 골라 주세요.", "请至少选择一个兴趣。", "Pick at least one interest.", "興味を1つ以上選んでください。"),
    "err_days": _t("가능한 요일을 하나 이상 골라 주세요.", "请至少选择一天。", "Pick at least one day.", "曜日を1つ以上選んでください。"),
    "err_time": _t("종료 시간은 시작 시간보다 30분 이상 늦어야 해요.", "结束时间须比开始时间晚至少30分钟。", "The end time must be at least 30 minutes after the start.", "終了時間は開始時間より30分以上あとにしてください。"),
    "err_level": _t("언어 수준을 골라 주세요.", "请选择语言水平。", "Pick a language level.", "語学レベルを選んでください。"),
    # 추천
    "rec_title": _t("추천 상대", "推荐伙伴", "Suggested partners", "おすすめの相手"),
    "rec_badge": _t("오늘의 매칭", "今日匹配", "Today's matches", "今日のマッチ"),
    "rec_count": _t("{n}명", "{n}人", "{n} found", "{n}人"),
    "overlap": _t("겹치는 시간", "重合时间", "Shared time", "重なる時間"),
    "book": _t("30분 약속 잡기", "预约30分钟", "Book 30 minutes", "30分の約束をする"),
    "points": _t("{n}점", "{n}分", "{n}", "{n}点"),
    "points_detail": _t("관심사 {i} + 언어 {l}", "兴趣 {i} + 语言 {l}", "Interests {i} + level {l}", "興味 {i} + 語学 {l}"),
    "no_common": _t("공통 관심사 없음", "没有共同兴趣", "No shared interests", "共通の興味なし"),
    "stale": _t("프로필이 바뀌었어요. ‘매칭 찾기’를 누르면 새로 추천해요.", "资料已更改。点击“寻找匹配”获取新的推荐。", "Your profile changed. Press “Find matches” to refresh.", "プロフィールが変わりました。「マッチングを探す」を押すと更新されます。"),
    "empty_title": _t("겹치는 시간이 있는 상대가 없어요", "没有时间重合的伙伴", "No one shares your free time yet", "時間が重なる相手がいません"),
    "empty_sub": _t("요일을 더 고르거나 시간을 넓혀 보세요.", "试试多选几天或放宽时间。", "Try more days or a wider time range.", "曜日を増やすか、時間を広げてみてください。"),
    "uni": _t("예시대학 {x}", "示例大学 {x}", "Example Univ. {x}", "サンプル大学 {x}"),
    # 진행 방법
    "how": _t("어떻게 진행되나요?", "如何使用？", "How does it work?", "ご利用の流れ"),
    "how1": _t("프로필 입력", "填写资料", "Fill in profile", "プロフィール入力"),
    "how1s": _t("학교 · 관심사 · 공강 시간", "学校 · 兴趣 · 空课时间", "School, interests, free time", "大学・興味・空きコマ"),
    "how2": _t("매칭 찾기", "寻找匹配", "Find matches", "マッチング"),
    "how2s": _t("30분 이상 겹치는 상대", "至少有30分钟重合", "30+ shared minutes", "30分以上重なる相手"),
    "how3": _t("약속 잡기", "预约", "Book a chat", "約束する"),
    "how3s": _t("양쪽 현지 시각으로 확인", "按双方当地时间确认", "Shown in both local times", "双方の現地時刻で確認"),
    "stat_1": _t("시연용 예시 학생", "演示用示例学生", "Sample students", "デモ用サンプル学生"),
    "stat_2": _t("{n}명", "{n}名", "{n} people", "{n}人"),
    "banner_1": _t("대화카드로 가볍게 시작해요", "用对话卡轻松开场", "Break the ice with talk cards", "会話カードで気軽にスタート"),
    "banner_2": _t("처음 만나는 어색함은 NO! 질문 카드로 30분이 순삭", "告别初次见面的尴尬！问题卡让30分钟一闪而过", "No more awkward starts. Questions make 30 minutes fly by.", "初対面の気まずさはナシ！質問カードで30分があっという間"),
    "banner_btn": _t("대화카드 보러가기", "查看对话卡", "See talk cards", "会話カードを見る"),
    # 약속
    "confirm_title": _t("약속 확정", "确认预约", "Confirm meetup", "約束の確定"),
    "confirm_sub": _t("날짜와 양쪽 현지 시각을 확인해 주세요", "请确认日期和双方当地时间", "Check the date and both local times", "日付と双方の現地時刻をご確認ください"),
    "pick_slot": _t("다른 시간 고르기 (한국 시간)", "选择其他时间（韩国时间）", "Choose another time (Korea time)", "別の時間を選ぶ（韓国時間）"),
    "confirm_btn": _t("약속 확정", "确认预约", "Confirm meetup", "約束を確定"),
    "back": _t("추천으로 돌아가기", "返回推荐", "Back to matches", "おすすめに戻る"),
    "you": _t("나", "我", "You", "自分"),
    "booked": _t("약속을 확정했어요! 내 약속에 추가했어요.", "预约成功！已添加到我的预约。", "It's booked! Added to My meetups.", "約束を確定しました！予定に追加しました。"),
    "conflict": _t("그 시간에는 이미 약속이 있어요. 다른 시간을 골라 주세요.", "该时间已有预约，请选择其他时间。", "You already have a meetup then. Choose another time.", "その時間にはすでに約束があります。別の時間を選んでください。"),
    "expired": _t("이미 지난 시간이에요. 매칭을 다시 찾아 주세요.", "该时间已过，请重新匹配。", "That time has passed. Please find matches again.", "その時間は過ぎています。もう一度マッチングを探してください。"),
    "cards_for": _t("이런 이야기로 시작해 보세요", "可以从这些话题开始", "Try starting with these", "こんな話題から始めてみよう"),
    "appts_title": _t("내 약속", "我的预约", "My meetups", "予定"),
    "appts_sub": _t("확정한 30분 약속이에요. 시연용이라 실제 채팅방이나 화상 링크는 만들어지지 않아요.", "已确认的30分钟预约。演示版不会创建真实的聊天室或视频链接。", "Your confirmed 30-minute meetups. This demo does not create real chat rooms or video links.", "確定した30分の約束です。デモ版のため、実際のチャットルームやビデオリンクは作成されません。"),
    "appts_empty": _t("아직 약속이 없어요", "还没有预约", "No meetups yet", "まだ約束がありません"),
    "appts_empty_sub": _t("추천 상대와 30분 약속을 잡아 보세요.", "和推荐伙伴约30分钟吧。", "Book 30 minutes with a suggested partner.", "おすすめの相手と30分の約束をしてみましょう。"),
    "cancel": _t("약속 취소", "取消预约", "Cancel", "キャンセル"),
    "past": _t("지난 약속", "已结束", "Past", "終了"),
    "cards_title": _t("대화카드", "对话卡", "Talk cards", "会話カード"),
    "cards_sub": _t("주제와 상대 언어 표현을 미리 준비했어요", "提前准备好的话题和对方语言的表达", "Ready-made topics with a phrase in your partner's language", "話題と相手の言語のフレーズを用意しました"),
    "phrase_lang": _t("표현 언어", "表达语言", "Phrase language", "フレーズの言語"),
    "phrase": _t("이렇게 말해 보세요", "可以这样说", "Try saying", "こう言ってみよう"),
    "footer_demo": _t("화면의 인물과 대학은 모두 가상 예시입니다.", "页面中的人物和大学均为虚构示例。", "All people and universities shown are fictional examples.", "画面の人物と大学はすべて架空の例です。"),
    "footer_mail": _t("학교 메일은 인증번호를 보내는 데만 쓰고 저장하지 않습니다.", "学校邮箱仅用于发送验证码，不会保存。", "Your university email is used only to send the code and is not stored.", "大学のメールは認証番号の送信にのみ使用し、保存しません。"),
    "footer_mail_demo": _t("학교 메일 인증은 시연용으로 주소 형식만 확인합니다.", "学校邮箱验证为演示功能，仅检查地址格式。", "Email verification is a demo that only checks the address format.", "大学メール認証はデモ用で、アドレスの形式のみを確認します。"),
    "footer_name": _t("자매대학 교류 플랫폼", "姐妹院校交流平台", "Sister-university exchange", "姉妹校交流プラットフォーム"),
}

INTERESTS = {
    "kpop": _t("K-pop", "K-pop", "K-pop", "K-pop"),
    "data": _t("데이터", "数据", "Data", "データ"),
    "movie": _t("영화", "电影", "Movies", "映画"),
    "travel": _t("여행", "旅行", "Travel", "旅行"),
    "game": _t("게임", "游戏", "Games", "ゲーム"),
    "cooking": _t("요리", "烹饪", "Cooking", "料理"),
    "sports": _t("스포츠", "运动", "Sports", "スポーツ"),
    "book": _t("책", "阅读", "Books", "本"),
}
LEVEL_TEXT = {
    "beginner": _t("초급", "初级", "Beginner", "初級"),
    "intermediate": _t("중급", "中级", "Intermediate", "中級"),
    "advanced": _t("고급", "高级", "Advanced", "上級"),
}
COUNTRIES = {
    "kr": _t("한국", "韩国", "Korea", "韓国"),
    "jp": _t("일본", "日本", "Japan", "日本"),
    "vn": _t("베트남", "越南", "Vietnam", "ベトナム"),
    "tw": _t("대만", "台湾", "Taiwan", "台湾"),
    "th": _t("태국", "泰国", "Thailand", "タイ"),
}
CITIES = {
    "jp": _t("도쿄", "东京", "Tokyo", "東京"),
    "vn": _t("하노이", "河内", "Hanoi", "ハノイ"),
    "tw": _t("타이베이", "台北", "Taipei", "台北"),
}
WEEKDAYS = {
    "ko": list("월화수목금토일"),
    "zh": ["周一", "周二", "周三", "周四", "周五", "周六", "周日"],
    "en": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
    "ja": list("月火水木金土日"),
}
MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# 표현 언어: 상대 국가 -> 언어 이름
PHRASE_LANGS = {
    "jp": _t("일본어", "日语", "Japanese", "日本語"),
    "vn": _t("베트남어", "越南语", "Vietnamese", "ベトナム語"),
    "cn": _t("중국어(간체)", "中文（简体）", "Chinese (Simplified)", "中国語（簡体字）"),
    "tw": _t("중국어(번체)", "中文（繁体）", "Chinese (Traditional)", "中国語（繁体字）"),
    "th": _t("태국어", "泰语", "Thai", "タイ語"),
    "kr": _t("한국어", "韩语", "Korean", "韓国語"),
}

# 미리 만든 대화 카드. q=주제 질문, m=표현의 뜻, p=상대 언어 표현
CARDS = [
    {"id": "intro", "icon": "wave",
     "title": _t("자기소개", "自我介绍", "Introductions", "自己紹介"),
     "q": _t("이름과 전공, 요즘 빠져 있는 것 하나를 소개해 볼까요?", "介绍一下你的名字、专业和最近着迷的一件事吧？", "Share your name, your major and one thing you're into lately.", "名前と専攻、最近ハマっていることを一つ紹介しませんか？"),
     "m": _t("만나서 반가워요.", "很高兴认识你。", "Nice to meet you.", "お会いできてうれしいです。"),
     "p": {"jp": "お会いできてうれしいです。", "vn": "Rất vui được gặp bạn.", "cn": "很高兴认识你。", "tw": "很高興認識你。", "th": "ยินดีที่ได้รู้จัก", "kr": "만나서 반가워요."}},
    {"id": "campus", "icon": "campus",
     "title": _t("캠퍼스 생활", "校园生活", "Campus life", "キャンパスライフ"),
     "q": _t("공강 시간에는 주로 어디에서 무엇을 하나요?", "没课的时候你通常在哪里做什么？", "Where do you go and what do you do between classes?", "空きコマはいつもどこで何をしていますか？"),
     "m": _t("전공이 뭐예요?", "你的专业是什么？", "What's your major?", "専攻は何ですか？"),
     "p": {"jp": "専攻は何ですか？", "vn": "Bạn học ngành gì?", "cn": "你的专业是什么？", "tw": "你的主修是什麼？", "th": "คุณเรียนสาขาอะไร", "kr": "전공이 뭐예요?"}},
    {"id": "hobby", "icon": "hobby",
     "title": _t("취미", "爱好", "Hobbies", "趣味"),
     "q": _t("주말에 시간 가는 줄 모르고 하는 일이 있나요?", "周末有什么让你忘记时间的事吗？", "What makes you lose track of time on weekends?", "週末、時間を忘れてしまうことはありますか？"),
     "m": _t("취미가 뭐예요?", "你的爱好是什么？", "What are your hobbies?", "趣味は何ですか？"),
     "p": {"jp": "趣味は何ですか？", "vn": "Sở thích của bạn là gì?", "cn": "你的爱好是什么？", "tw": "你的興趣是什麼？", "th": "งานอดิเรกของคุณคืออะไร", "kr": "취미가 뭐예요?"}},
    {"id": "food", "icon": "food",
     "title": _t("음식", "美食", "Food", "食べ物"),
     "q": _t("친구가 놀러 오면 꼭 먹이고 싶은 음식은 무엇인가요?", "朋友来玩时，你一定会推荐什么美食？", "What dish would you insist a visiting friend try?", "友だちが遊びに来たら、必ず食べてほしい料理は？"),
     "m": _t("무슨 음식을 좋아해요?", "你喜欢吃什么？", "What food do you like?", "どんな食べ物が好きですか？"),
     "p": {"jp": "どんな食べ物が好きですか？", "vn": "Bạn thích món ăn nào?", "cn": "你喜欢吃什么？", "tw": "你喜歡吃什麼？", "th": "คุณชอบอาหารอะไร", "kr": "무슨 음식을 좋아해요?"}},
    {"id": "travel", "icon": "travel",
     "title": _t("여행", "旅行", "Travel", "旅行"),
     "q": _t("우리 동네에서 하루를 보낸다면 어디를 추천하나요?", "如果在你的城市玩一天，你推荐去哪里？", "If I had one day in your city, where should I go?", "あなたの街で一日過ごすなら、どこがおすすめ？"),
     "m": _t("어디를 추천해요?", "你推荐去哪里？", "Where do you recommend?", "どこがおすすめですか？"),
     "p": {"jp": "どこがおすすめですか？", "vn": "Bạn gợi ý nơi nào?", "cn": "你推荐去哪里？", "tw": "你推薦去哪裡？", "th": "คุณแนะนำที่ไหน", "kr": "어디를 추천해요?"}},
    {"id": "music", "icon": "music",
     "title": _t("음악", "音乐", "Music", "音楽"),
     "q": _t("요즘 가장 많이 듣는 노래 한 곡을 서로 추천해 볼까요?", "互相推荐一首最近听得最多的歌吧？", "Swap one song you've had on repeat lately.", "最近一番聴いている曲をお互いにおすすめしませんか？"),
     "m": _t("어떤 음악을 들어요?", "你听什么音乐？", "What music do you listen to?", "どんな音楽を聴きますか？"),
     "p": {"jp": "どんな音楽を聴きますか？", "vn": "Bạn nghe nhạc gì?", "cn": "你听什么音乐？", "tw": "你聽什麼音樂？", "th": "คุณฟังเพลงแบบไหน", "kr": "어떤 음악을 들어요?"}},
]


def fmt_date(dt, lang):
    wd = WEEKDAYS[lang][dt.weekday()]
    if lang == "ko":
        return f"{dt.month}월 {dt.day}일 ({wd})"
    if lang == "en":
        return f"{wd}, {MONTHS_EN[dt.month - 1]} {dt.day}"
    return f"{dt.month}月{dt.day}日（{wd}）"
