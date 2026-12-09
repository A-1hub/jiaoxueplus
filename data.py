SCALE_LABELS = ["非常不符合", "比较不符合", "一般", "比较符合", "非常符合"]

ROLES = {
    "admin": {"label": "系统管理员", "short": "admin"},
    "teacher": {"label": "中小学教师", "short": "教师", "code": "问卷1（教师版）"},
    "education_manager": {"label": "教学管理者", "short": "管理者", "code": "问卷2（教学管理者版）"},
    "student": {"label": "中小学学生", "short": "学生", "code": "问卷3（学生版）"},
    "school": {"label": "学校教务处／数字化负责人", "short": "学校", "code": "佐证材料提交"},
}

RESPONDENT_ROLES = ["teacher", "education_manager", "student", "school"]

QUESTIONS = {
    "teacher": {
        "intro": "尊敬的老师：您好！我们是陕西师范大学教育学部信息技术课程与教学研究中心。为了解中小学教学数字化转型成熟度情况，特邀请您填写本问卷。本次调查以匿名方式进行，结果仅用于教育科学研究。整份问卷填写大约需要5-10分钟。衷心感谢您的支持与配合！",
        "sections": [
            {"key": "basic", "name": "第一部分 基本情况", "intro": ""},
            {"key": "scale", "name": "第二部分 中小学教学数字化转型成熟度情况", "intro": "请根据您教学的实际情况，对以下描述进行评价。1=非常不符合，2=比较不符合，3=一般，4=比较符合，5=非常符合。"},
        ],
        "questions": [
            {"section": "basic", "sort": 1, "title": "您的性别：", "type": "single", "options": ["男", "女"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 2, "title": "您的年龄：", "type": "single", "options": ["25岁以下", "25-30岁", "31-40岁", "41-50岁", "50岁以上"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 3, "title": "您的教龄：", "type": "single", "options": ["0-5年", "6-10年", "11-20年", "21-30年", "30年以上"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 4, "title": "您的最高学历：", "type": "single", "options": ["博士", "硕士", "本科", "大专", "大专以下"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 5, "title": "您的职称：", "type": "single", "options": ["未评级", "初级（或二级、三级）", "中级（或一级）", "副高级", "正高级"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 6, "title": "您目前任教的学段：", "type": "single", "options": ["小学低年级（1-3年级）", "小学高年级（4-6年级）", "初中（7-9年级）", "高中（10-12年级）"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 7, "title": "您所任教的科目：", "type": "single", "options": ["语文英语等文科课程", "数学物理等理科课程", "信息技术及其他技术设计类课程", "音体美等课程"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 8, "title": "您学校的所在地：", "type": "single", "options": ["城市", "县城", "乡镇", "农村"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 9, "title": "结合您在日常教学中的实际态度与做法，您认为自己最符合以下哪种类型？", "type": "single", "options": [
                "对数字化教学抱有积极探索和实践的态度，经常主动尝试新方法。",
                "以观望的态度对待数字化教学，通常等别人用出效果了再考虑跟进。",
                "对数字化教学表现出明确的拒绝或不合作态度，更倾向于传统教学。",
            ], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 10, "title": "您认为当前阻碍您进一步开展数字化教学的主要原因是什么？（多选）", "type": "multi", "options": [
                "已经习惯了传统的备课与授课模式，改变原有习惯比较困难。",
                "自身缺乏相应的知识和技能，不知道该如何开展数字化教学。",
                "面对新技术或新流程，担心脱离教学舒适区后课堂失控，对未来教学效果缺乏信心。",
                "数字化教学需要耗费比传统教学多得多的时间，繁重的日常任务导致精力难以兼顾。",
                "学校缺乏专项经费支持开展数字化教学。",
            ], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 11, "title": "在日常教学中，您更认同以下哪种教学观念？", "type": "single", "options": [
                "教师的主要任务是讲清知识点，课堂上保持良好秩序并辅以大量练习，是保证教学质量的关键。",
                "教学的核心是引导学生主动探究和建构知识，教师应根据学生的需求和反馈灵活调整教学方式。",
                "在不同课型中，会根据实际情况将二者结合使用。",
            ], "required": True, "scored": False, "dimension": ""},
            {"section": "scale", "sort": 12, "title": "我了解学校的教学数字化转型规划，并且觉得它符合我的日常教学实际。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "规划与治理参与"},
            {"section": "scale", "sort": 13, "title": "学校推进教学数字化转型的步骤很清晰，责任分工明确，我能清楚知道自己在其中需要做什么。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "规划与治理参与"},
            {"section": "scale", "sort": 14, "title": "学校会倾听我们一线教师的意见，并能根据实际教学中遇到的问题，及时调整教学数字化转型方案。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "规划与治理参与"},
            {"section": "scale", "sort": 15, "title": "学校或上级部门提供的数字化培训，能切实提升我的数字化教学能力。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "支持与激励"},
            {"section": "scale", "sort": 16, "title": "在开展数字化教学时，我能切实感受到学校在绩效考核或评优评先中给予的认可与倾斜。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "支持与激励"},
            {"section": "scale", "sort": 17, "title": "校园内的网络稳定且高速，能够满足我的日常教学需求。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "数字环境与运维"},
            {"section": "scale", "sort": 18, "title": "学校的智慧教室等空间功能完善，我能很方便地开展日常教学活动。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "数字环境与运维"},
            {"section": "scale", "sort": 19, "title": "学校配备的教师端和学生端设备性能良好、操作流畅，能满足我的课堂教学需求。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "数字环境与运维"},
            {"section": "scale", "sort": 20, "title": "我在教学中遇到设备或平台故障时，维修人员能迅速响应并妥善解决。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "数字环境与运维"},
            {"section": "scale", "sort": 21, "title": "我能够根据教学内容或是学生学习需求，获取技术丰富型的教学资源。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "资源获取"},
        ],
    },
    "education_manager": {
        "intro": "尊敬的领导：您好！我们是陕西师范大学教育学部信息技术课程与教学研究中心。为了解中小学教学数字化转型成熟度情况，特邀请您填写本问卷。本次调查以匿名方式进行，结果仅用于教育科学研究。整份问卷填写大约需要5-10分钟。衷心感谢您的支持与配合！",
        "sections": [
            {"key": "basic", "name": "第一部分 基本情况", "intro": ""},
            {"key": "scale", "name": "第二部分 中小学教学数字化转型成熟度情况", "intro": "请根据您学校的实际情况，对以下描述进行评价。1=非常不符合，2=比较不符合，3=一般，4=比较符合，5=非常符合。"},
        ],
        "questions": [
            {"section": "basic", "sort": 1, "title": "您的性别：", "type": "single", "options": ["男", "女"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 2, "title": "您的教龄：", "type": "single", "options": ["0-5年", "6-10年", "11-20年", "21-30年", "30年以上"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 3, "title": "您的最高学历：", "type": "single", "options": ["博士", "硕士", "本科", "大专", "大专以下"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 4, "title": "您的职称：", "type": "single", "options": ["未评级", "初级（或二级、三级）", "中级（或一级）", "副高级", "正高级"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 5, "title": "您的当前职务：", "type": "single", "options": ["教研组长/年级组长", "教务处主任/副主任", "校级教学领导（校长/副校长）"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 6, "title": "您参与或负责数字化教学工作的年限：", "type": "single", "options": ["2年及以下", "3-5年", "6-10年", "10年以上"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 7, "title": "学校的学段属于：", "type": "single", "options": ["小学", "初中", "高中", "完全中学", "九年一贯制学校", "十二年一贯制学校"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 8, "title": "学校的所在地：", "type": "single", "options": ["城市", "县城", "乡镇", "农村"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 9, "title": "学校的数字化发展定位属于：", "type": "single", "options": ["省级/国家级标杆校/示范校", "市级/区（县）级试点校", "普通学校"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 10, "title": "我坚信数字技术能重塑我校的教学生态，并对学校持续推进教学数字化转型抱有积极的期待。", "type": "scale", "options": [], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 11, "title": "您认为自己的角色定位更符合以下哪种描述？", "type": "single", "options": [
                "我能落实上级布置的数字化教学常规任务，但在运用数字技术变革教学的理念和模式方面，仍处于摸索阶段。",
                "我对数字化教学转型的理念理解比较超前，但受限于现实条件，实践落地存在差距。",
                "我不仅具备前瞻的转型理念，还能带动全校推进转型，实现教学模式创新、构建了数字化教学生态。",
            ], "required": True, "scored": False, "dimension": ""},
            {"section": "scale", "sort": 12, "title": "我校制定的教学数字化转型规划，既符合上级政策要求，又结合了本校的实际情况。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "规划与监测"},
            {"section": "scale", "sort": 13, "title": "我校已将规划转化为具体的行动方案，各阶段任务、部门分工以及所需的人财物资源保障都很明确。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "规划与监测"},
            {"section": "scale", "sort": 14, "title": "我校会定期检查和评估转型进展，能根据问题及时优化实施方案，并有更新和修订记录。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "规划与监测"},
            {"section": "scale", "sort": 15, "title": "我校成立了专门统筹教学数字化转型的领导小组或工作专班，部门职责分工明确，统筹推进顺畅。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "组织与保障"},
            {"section": "scale", "sort": 16, "title": "我校配备了充足的数字化教学专职技术支撑人员，能有效保障日常教学平台的稳定运行与维护。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "组织与保障"},
            {"section": "scale", "sort": 17, "title": "我校经费供应充足且来源渠道广泛，能够有力保障教学数字化转型的持续发展和创新（如教学软硬件采购）。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "组织与保障"},
            {"section": "scale", "sort": 18, "title": "我校建立了针对教学数字化转型的激励制度（如纳入课题申请、教学考核、评优倾斜等），能有效调动教师参与教学创新的积极性。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "组织与保障"},
            {"section": "scale", "sort": 19, "title": "我校已建成涵盖多学科、多类型（如课件、微课、题库等）的校本数字教学资源库，能满足日常教学需求。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "资源建设与共享"},
            {"section": "scale", "sort": 20, "title": "我校建立了常态化的校际教学资源共建共享机制，并积极引入国家或区域平台的优质教学资源。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "资源建设与共享"},
            {"section": "scale", "sort": 21, "title": "我校制定了明确的数字资源准入审核标准与定期更新机制，确保资源内容的科学性。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "资源建设与共享"},
        ],
    },
    "student": {
        "intro": "亲爱的同学：你好！我们是陕西师范大学教育学部信息技术课程与教学研究中心。为了解中小学教学数字化转型成熟度情况，特邀请你填写本问卷。请你认真阅读所有题目，按照自己的真实想法作答。本次调查以匿名方式进行，结果仅用于教育科学研究。整份问卷填写大约需要5-10分钟，请认真作答。衷心感谢你的支持与配合！",
        "sections": [
            {"key": "basic", "name": "第一部分 基本情况", "intro": ""},
            {"key": "scale", "name": "第二部分 中小学生数字化学习情况", "intro": "请根据你的真实感受，给下面的句子打分。1=非常不符合，2=比较不符合，3=一般，4=比较符合，5=非常符合。"},
        ],
        "questions": [
            {"section": "basic", "sort": 1, "title": "你的性别：", "type": "single", "options": ["男", "女"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 2, "title": "你的年级：", "type": "single", "options": ["小学低年级（1-3年级）", "小学高年级（4-6年级）", "初中（7-9年级）", "高中（10-12年级）"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 3, "title": "是否为独生子女？", "type": "single", "options": ["是", "否"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 4, "title": "你平时用平板电脑、学习机或学习软件（如小猿搜题、英语流利说等）来学习的频率是？", "type": "single", "options": ["几乎不用", "偶尔使用", "经常使用", "总是使用"], "required": True, "scored": False, "dimension": ""},
            {"section": "basic", "sort": 5, "title": "在使用数字教育类产品时，你的父母通常会怎么做？（可多选）", "type": "multi", "options": [
                "告诉我使用要求（如保护隐私）。",
                "指导我怎么用（如分辨坏信息）。",
                "限制我的使用时间，或者不让我看某些内容。",
                "经常检查我看了什么，或者问我在网上的情况。",
                "父母很少关注我使用电子产品的情况。",
            ], "required": True, "scored": False, "dimension": ""},
            {"section": "scale", "sort": 6, "title": "上课用平板或电脑时，学校的网速很快，不会一直转圈圈或掉线。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "数字环境体验"},
            {"section": "scale", "sort": 7, "title": "学校的“智慧教室”“创客教室”或“创新实验室”很好用，在里面上课让我觉得更有意思。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "数字环境体验"},
            {"section": "scale", "sort": 8, "title": "我上课用的平板或电脑等设备，用起来很顺畅（不卡）。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "数字环境体验"},
            {"section": "scale", "sort": 9, "title": "我能够随时找到我想学或满足我学习需求的数字学习资源（如学科课程、科普教育和跨学科学习等资源）。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "资源供给"},
            {"section": "scale", "sort": 10, "title": "我觉得平台上的学习资料很好用，我也很喜欢用它们来学习。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "资源供给"},
            {"section": "scale", "sort": 11, "title": "现在上课学的内容，不仅让我记住了知识，还能让我学会怎么解决生活中的实际问题。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "教学方式变革"},
            {"section": "scale", "sort": 12, "title": "老师经常布置一些需要用到多个学科知识（比如数学+科学）才能完成的任务或活动。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "教学方式变革"},
            {"section": "scale", "sort": 13, "title": "老师讲课时，会帮我理清不同知识点之间的联系，让我觉得学到的知识像一张网，而不是零碎的一块一块。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "教学方式变革"},
            {"section": "scale", "sort": 14, "title": "老师上课不会总是从头讲到尾，会让我们用数字工具（如平板或AI），进行小组合作或自己探究来学习。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "数据驱动学习"},
            {"section": "scale", "sort": 15, "title": "老师上课时，会根据我们线上（如平板）的答题情况或反馈，随时调整讲课的快慢和内容，我能跟上这种节奏。", "type": "scale", "options": [], "required": True, "scored": True, "dimension": "数据驱动学习"},
        ],
    },
}

EVIDENCE_ITEMS = [
    {"slot": 1, "title": "转型规划文本", "desc": "学校近三年制定的教学数字化转型规划文本，需包含明确的愿景、目标与定位。", "hint": "方案制度类请提供正式发布稿或盖章件（Word/PDF/照片均可）。"},
    {"slot": 2, "title": "实施方案与任务分解表", "desc": "推进该规划的具体实施方案与任务分解表，需标明阶段划分、时间节点与责任部门。", "hint": "建议提供附表，标明责任部门与时间节点。"},
    {"slot": 3, "title": "监测报告与修订记录", "desc": "近期的规划实施监测报告、年度总结或修订记录，证明学校存在常态化的监测与动态调整机制。", "hint": "年度总结、督导报告、修订记录均可。"},
    {"slot": 4, "title": "网络环境技术参数", "desc": "学校网络环境技术参数清单（如出口带宽、校园网覆盖率），如有近期网络测速截图请一并提供。", "hint": "建议附测速截图。"},
    {"slot": 5, "title": "新型教学空间清单与照片", "desc": "智慧教室、创客空间等新型教学空间的建设清单与实景照片，并附带近一学期的空间使用排课表。", "hint": "清单 + 照片 + 排课表三件套。"},
    {"slot": 6, "title": "师生终端设备台账", "desc": "师生教学终端设备台账，列明当前的师机比、生机比以及主要设备的更新周期。", "hint": "请标明师机比、生机比。"},
    {"slot": 7, "title": "运维制度与报修台账", "desc": "学校设施设备运维管理制度文件，以及近一个月的报修处理台账记录。", "hint": "制度文件 + 近一个月台账。"},
    {"slot": 8, "title": "数据采集标准与学情分析样例", "desc": "教与学数据采集标准与管理制度文件，并附上1-2份基于平台数据生成的学情分析报告样例。", "hint": "标准文件 + 1-2 份学情分析报告。"},
    {"slot": 9, "title": "数据安全与隐私保护", "desc": "教与学数据安全与隐私保护管理制度、伦理审查机制文件，以及近期的数据安全培训记录。", "hint": "制度 + 伦理审查机制 + 培训记录。"},
    {"slot": 10, "title": "弹性排课与跨班级管理", "desc": "学校弹性排课、跨班级/跨年级教学管理的制度文件及本学期的实际排课运行台账。", "hint": "制度文件 + 本学期排课台账。"},
]

ALLOWED_EVIDENCE_EXT = ["docx", "doc", "pdf", "jpg", "jpeg", "png", "zip"]
