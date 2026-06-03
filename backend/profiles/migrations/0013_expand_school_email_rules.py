from django.db import migrations


RAW_RULES = [
    ("中山大学", ["mail2.sysu.edu.cn"]),
    ("暨南大学", ["jnu.edu.cn"]),
    ("汕头大学", ["stu.edu.cn"]),
    ("华南理工大学", ["scut.edu.cn", "mail.scut.edu.cn"]),
    ("华南农业大学", ["scau.edu.cn", "stu.scau.edu.cn", "mail.stu.scau.edu.cn"]),
    ("广东海洋大学", ["gdou.edu.cn"]),
    ("广州医科大学", ["stu.gzhmu.edu.cn"]),
    ("广东医科大学", ["gdmu.edu.cn"]),
    ("广州中医药大学", ["gzucm.edu.cn", "stu.gzucm.edu.cn"]),
    ("广东药科大学", ["gdpu.edu.cn"]),
    ("华南师范大学", ["scnu.edu.cn", "m.scnu.edu.cn"]),
    ("韶关学院", ["sgu.edu.cn"]),
    ("惠州学院", ["hzu.edu.cn"]),
    ("韩山师范学院", ["hstc.edu.cn"]),
    ("岭南师范学院", ["lingnan.edu.cn"]),
    ("肇庆学院", ["stu.zqu.edu.cn"]),
    ("嘉应学院", ["jyu.edu.cn"]),
    ("广州体育学院", ["gzsport.edu.cn"]),
    ("广州美术学院", ["gzarts.edu.cn"]),
    ("星海音乐学院", ["xhcom.edu.cn"]),
    ("广东技术师范大学", ["gpnu.edu.cn", "gdin.edu.cn"]),
    ("深圳大学", ["email.szu.edu.cn", "mails.szu.edu.cn"]),
    ("广东财经大学", ["gdufe.edu.cn"]),
    ("广州大学", ["e.gzhu.edu.cn"]),
    ("广州航海学院", ["gzhmt.edu.cn"]),
    ("广东警官学院", ["gdppla.edu.cn"]),
    ("仲恺农业工程学院", ["zhku.edu.cn"]),
    ("五邑大学", ["wyu.edu.cn", "stu.wyu.edu.cn"]),
    ("广东金融学院", ["m.gduf.edu.cn"]),
    ("广东石油化工学院", ["gdupt.edu.cn"]),
    ("东莞理工学院", ["dgut.edu.cn"]),
    ("广东工业大学", ["gdut.edu.cn", "mail2.gdut.edu.cn"]),
    ("广东外语外贸大学", ["gdufs.edu.cn"]),
    ("佛山科学技术学院", ["fosu.edu.cn"]),
    ("南方医科大学", ["smu.edu.cn", "i.smu.edu.cn"]),
    ("广东第二师范学院", ["gdei.edu.cn"]),
    ("南方科技大学", ["mail.sustech.edu.cn"]),
    ("深圳技术大学", ["stumail.sztu.edu.cn"]),
    ("北京师范大学-香港浸会大学联合国际学院", ["uic.edu.cn"]),
    ("广东以色列理工学院", ["gtiit.edu.cn"]),
    ("深圳北理莫斯科大学", ["smbu.edu.cn"]),
    ("香港科技大学（广州）", ["connect.hkust-gz.edu.cn"]),
    ("香港城市大学（东莞）", ["cityu-dg.edu.cn"]),
    ("香港大学", ["connect.hku.hk"]),
    ("香港中文大学", ["link.cuhk.edu.hk"]),
    ("香港科技大学", ["connect.ust.hk"]),
    ("香港城市大学", ["my.cityu.edu.hk"]),
    ("香港理工大学", ["connect.polyu.hk"]),
    ("香港浸会大学", ["life.hkbu.edu.hk", "hkbu.edu.hk"]),
    ("岭南大学（香港）", ["ln.edu.hk"]),
    ("香港教育大学", ["s.eduhk.hk"]),
    ("香港都会大学", ["live.hkmu.edu.hk", "live.ouhk.edu.hk"]),
    ("香港树仁大学", ["hksyu.edu", "hksyu.edu.hk"]),
    ("香港恒生大学", ["hsu.edu.hk"]),
    ("香港演艺学院", ["hkapa.edu", "hkapa.edu.hk"]),
    ("香港珠海学院", ["chuhai.edu.hk"]),
    ("东华学院", ["twc.edu.hk"]),
    ("香港高等教育科技学院", ["thei.edu.hk"]),
    ("澳门大学", ["connect.um.edu.mo", "um.edu.mo"]),
    ("澳门理工大学", ["mpu.edu.mo"]),
    ("澳门科技大学", ["must.edu.mo"]),
    ("澳门城市大学", ["cityu.edu.mo"]),
    ("澳门旅游大学", ["utm.edu.mo"]),
    ("圣若瑟大学", ["usj.edu.mo"]),
    ("澳门镜湖护理学院", ["kwnc.edu.mo"]),
    ("澳门保安部队高等学校", ["fsm.gov.mo"]),
    ("北京大学", ["stu.pku.edu.cn", "bjmu.edu.cn"]),
    ("中国人民大学", ["ruc.edu.cn"]),
    ("清华大学", ["mails.tsinghua.edu.cn"]),
    ("北京交通大学", ["bjtu.edu.cn"]),
    ("北京工业大学", ["emails.bjut.edu.cn"]),
    ("北京航空航天大学", ["buaa.edu.cn"]),
    ("北京理工大学", ["bit.edu.cn"]),
    ("北京科技大学", ["xs.ustb.edu.cn"]),
    ("北京化工大学", ["buct.edu.cn"]),
    ("北京邮电大学", ["bupt.edu.cn"]),
    ("中国农业大学", ["cau.edu.cn", "mail.cau.edu.cn"]),
    ("北京林业大学", ["bjfu.edu.cn"]),
    ("北京协和医学院", ["pumc.edu.cn"]),
    ("北京中医药大学", ["bucm.edu.cn"]),
    ("北京师范大学", ["mail.bnu.edu.cn"]),
    ("首都师范大学", ["cnu.edu.cn"]),
    ("北京外国语大学", ["bfsu.edu.cn"]),
    ("中国传媒大学", ["mails.cuc.edu.cn"]),
    ("中央财经大学", ["email.cufe.edu.cn"]),
    ("对外经济贸易大学", ["uibe.edu.cn"]),
    ("外交学院", ["mail.cfau.edu.cn"]),
    ("中国人民公安大学", ["stu.ppsuc.edu.cn"]),
    ("北京体育大学", ["bsu.edu.cn"]),
    ("中央音乐学院", ["mail.ccom.edu.cn"]),
    ("中央美术学院", ["cafa.edu.cn"]),
    ("中央戏剧学院", ["zhongxi.cn"]),
    ("中央民族大学", ["muc.edu.cn"]),
    ("中国政法大学", ["cupl.edu.cn"]),
    ("华北电力大学", ["ncepu.edu.cn"]),
    ("中国矿业大学（北京）", ["student.cumtb.edu.cn"]),
    ("中国石油大学（北京）", ["cup.edu.cn"]),
    ("中国地质大学（北京）", ["cugb.edu.cn"]),
    ("中国科学院大学", ["mails.ucas.edu.cn", "mails.ucas.ac.cn"]),
    ("南开大学", ["mail.nankai.edu.cn"]),
    ("天津大学", ["tju.edu.cn"]),
    ("天津工业大学", ["tiangong.edu.cn", "stu.tiangong.edu.cn", "tjpu.edu.cn"]),
    ("天津医科大学", ["tmu.edu.cn"]),
    ("天津中医药大学", ["tjutcm.edu.cn"]),
    ("河北工业大学", ["stu.hebut.edu.cn"]),
    ("山西大学", ["sxu.edu.cn"]),
    ("太原理工大学", ["link.tyut.edu.cn"]),
    ("内蒙古大学", ["mail.imu.edu.cn"]),
    ("辽宁大学", ["smail.lnu.edu.cn"]),
    ("大连理工大学", ["mail.dlut.edu.cn"]),
    ("东北大学", ["mails.neu.edu.cn", "stu.neu.edu.cn", "stu.neuq.edu.cn"]),
    ("大连海事大学", ["dlmu.edu.cn"]),
    ("吉林大学", ["mails.jlu.edu.cn"]),
    ("延边大学", ["ybu.edu.cn"]),
    ("东北师范大学", ["nenu.edu.cn"]),
    ("哈尔滨工业大学", ["stu.hit.edu.cn"]),
    ("哈尔滨工程大学", ["hrbeu.edu.cn"]),
    ("东北农业大学", ["neau.edu.cn"]),
    ("东北林业大学", ["nefu.edu.cn"]),
    ("复旦大学", ["m.fudan.edu.cn", "fudan.edu.cn"]),
    ("同济大学", ["tongji.edu.cn"]),
    ("上海交通大学", ["sjtu.edu.cn"]),
    ("华东理工大学", ["mail.ecust.edu.cn"]),
    ("东华大学", ["mail.dhu.edu.cn"]),
    ("华东师范大学", ["stu.ecnu.edu.cn"]),
    ("上海外国语大学", ["shisu.edu.cn"]),
    ("上海财经大学", ["stu.sufe.edu.cn", "163.sufe.edu.cn"]),
    ("上海大学", ["shu.edu.cn", "student.shu.edu.cn"]),
    ("上海海洋大学", ["shou.edu.cn", "sfu.edu.cn"]),
    ("上海中医药大学", ["shutcm.edu.cn"]),
    ("上海科技大学", ["shanghaitech.edu.cn"]),
    ("南京大学", ["smail.nju.edu.cn"]),
    ("苏州大学", ["stu.suda.edu.cn"]),
    ("东南大学", ["seu.edu.cn"]),
    ("南京航空航天大学", ["nuaa.edu.cn"]),
    ("南京理工大学", ["njust.edu.cn"]),
    ("中国矿业大学", ["cumt.edu.cn"]),
    ("南京邮电大学", ["njupt.edu.cn"]),
    ("河海大学", ["hhu.edu.cn"]),
    ("江南大学", ["jiangnan.edu.cn"]),
    ("南京林业大学", ["njfu.edu.cn"]),
    ("南京信息工程大学", ["nuist.edu.cn"]),
    ("南京农业大学", ["stu.njau.edu.cn"]),
    ("南京医科大学", ["njmu.edu.cn"]),
    ("南京中医药大学", ["njucm.edu.cn"]),
    ("中国药科大学", ["cpu.edu.cn"]),
    ("南京师范大学", ["njnu.edu.cn"]),
    ("浙江大学", ["zju.edu.cn"]),
    ("中国美术学院", ["caa.edu.cn"]),
    ("安徽大学", ["ahu.edu.cn"]),
    ("中国科学技术大学", ["mail.ustc.edu.cn"]),
    ("合肥工业大学", ["mail.hfut.edu.cn"]),
    ("厦门大学", ["xmu.edu.cn"]),
    ("福州大学", ["fzu.edu.cn"]),
    ("南昌大学", ["ncu.edu.cn"]),
    ("山东大学", ["mail.sdu.edu.cn"]),
    ("中国海洋大学", ["ouc.edu.cn", "stu.ouc.edu.cn"]),
    ("中国石油大学（华东）", ["upc.edu.cn"]),
    ("郑州大学", ["zzu.edu.cn"]),
    ("河南大学", ["henu.edu.cn"]),
    ("武汉大学", ["whu.edu.cn"]),
    ("华中科技大学", ["hust.edu.cn"]),
    ("中国地质大学（武汉）", ["cug.edu.cn"]),
    ("武汉理工大学", ["whut.edu.cn"]),
    ("华中农业大学", ["webmail.hzau.edu.cn"]),
    ("华中师范大学", ["ccnu.edu.cn"]),
    ("中南财经政法大学", ["zuel.edu.cn"]),
    ("湘潭大学", ["xtu.edu.cn"]),
    ("湖南大学", ["hnu.edu.cn"]),
    ("中南大学", ["csu.edu.cn"]),
    ("湖南师范大学", ["hunnu.edu.cn", "smail.hunnu.edu.cn"]),
    ("广西大学", ["st.gxu.edu.cn"]),
    ("海南大学", ["hainanu.edu.cn"]),
    ("重庆大学", ["stu.cqu.edu.cn"]),
    ("西南大学", ["swu.edu.cn"]),
    ("四川大学", ["stu.scu.edu.cn"]),
    ("西南交通大学", ["my.swjtu.edu.cn"]),
    ("电子科技大学", ["std.uestc.edu.cn"]),
    ("西南石油大学", ["swpu.edu.cn"]),
    ("成都理工大学", ["cdut.edu.cn"]),
    ("四川农业大学", ["stu.sicau.edu.cn"]),
    ("成都中医药大学", ["cdutcm.edu.cn"]),
    ("西南财经大学", ["swufe.edu.cn"]),
    ("贵州大学", ["gzu.edu.cn"]),
    ("云南大学", ["stu.ynu.edu.cn"]),
    ("西藏大学", ["utibet.edu.cn"]),
    ("西北大学", ["nwu.edu.cn"]),
    ("西安交通大学", ["stu.xjtu.edu.cn"]),
    ("西北工业大学", ["mail.nwpu.edu.cn"]),
    ("西安电子科技大学", ["stu.xidian.edu.cn"]),
    ("长安大学", ["chd.edu.cn"]),
    ("西北农林科技大学", ["nwafu.edu.cn"]),
    ("陕西师范大学", ["snnu.edu.cn"]),
    ("兰州大学", ["lzu.edu.cn"]),
    ("青海大学", ["qhu.edu.cn"]),
    ("宁夏大学", ["stu.nxu.edu.cn"]),
    ("新疆大学", ["stu.xju.edu.cn"]),
    ("石河子大学", ["stu.shzu.edu.cn"]),
    ("国防科技大学", ["nudt.edu.cn"]),
    ("山西医科大学", ["sxmu.edu.cn"]),
]


def _make_school_code(domains, index):
    base = (domains[0] if domains else f"rule{index}").lower()
    base = base.replace(".", "_").replace("-", "_")
    return f"sch_{base}"[:64]


def _merge_rules():
    merged = {}
    for school_name, domains in RAW_RULES:
        cleaned = []
        for item in domains:
            d = str(item or "").strip().lower().lstrip("@")
            if d and d not in cleaned:
                cleaned.append(d)
        if not cleaned:
            continue
        if school_name not in merged:
            merged[school_name] = []
        for d in cleaned:
            if d not in merged[school_name]:
                merged[school_name].append(d)
    return merged


def seed_school_email_rules(apps, schema_editor):
    SchoolEmailRule = apps.get_model("profiles", "SchoolEmailRule")
    merged = _merge_rules()
    used_codes = set(
        SchoolEmailRule.objects.values_list("school_code", flat=True)
    )

    for idx, (school_name, domains) in enumerate(merged.items(), start=1):
        # 保留港中深原有规则（带学号正则）
        if school_name in {"香港中文大学（深圳）", "香港中文大学(深圳)"}:
            continue

        school_code = _make_school_code(domains, idx)
        if school_code in used_codes:
            school_code = f"{school_code[:56]}_{idx}"[:64]

        SchoolEmailRule.objects.update_or_create(
            school_code=school_code,
            defaults={
                "school_name": school_name,
                "school_type": "university",
                "domains": domains,
                "local_part_regex": "",
                "student_id_extract_regex": "",
                "education_level": None,
                "example": f"student@{domains[0]}",
                "is_active": True,
            },
        )
        used_codes.add(school_code)


class Migration(migrations.Migration):

    dependencies = [
        ("profiles", "0012_userprofile_employer_identity"),
    ]

    operations = [
        migrations.RunPython(seed_school_email_rules, migrations.RunPython.noop),
    ]

