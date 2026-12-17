import streamlit as st
import json, re, io, zipfile
from datetime import datetime

st.set_page_config(page_title="双哥导演｜AI短剧分镜工作台", page_icon="🎬", layout="wide")
st.markdown("""
<style>
.block-container{padding-top:1.5rem;max-width:1400px}
.hero{padding:24px;border-radius:16px;background:linear-gradient(120deg,#172033,#344766);color:white;margin-bottom:18px}
.hero p{color:#d8e0ef}
.small{color:#7b8494;font-size:12px}
[data-testid="stMetric"]{background:#f6f7fa;padding:12px;border-radius:10px}
</style>
""",unsafe_allow_html=True)

st.markdown('<div class="hero"><h1>🎬 双哥导演 · AI短剧分镜工作台</h1><p>基于双哥导演 Skill v7｜对白防串人版 · 独立网页工作台</p><p class="small">来源方法归属：用户提供的双哥导演 Skill v7。网页化实现，非原作者官方产品。</p></div>',unsafe_allow_html=True)

if "project" not in st.session_state:
    st.session_state.project={"name":"新建短剧项目","script":"","duration":30,"ratio":"9:16","style":"","characters":[],"shots":[],"dialogues":[],"image_ok":False,"video_prompts":"","h3":""}
p=st.session_state.project

with st.sidebar:
    st.header("项目设置")
    p["name"]=st.text_input("项目名称",p["name"])
    p["duration"]=st.number_input("成片时长（秒）",min_value=15,max_value=600,value=int(p["duration"]),step=15)
    p["ratio"]=st.selectbox("画幅",["9:16","16:9","1:1"],index=["9:16","16:9","1:1"].index(p["ratio"]))
    st.divider()
    st.caption("模型接口（可选）")
    api_base=st.text_input("OpenAI兼容 API Base URL",placeholder="https://api.openai.com/v1")
    model=st.text_input("模型名称",placeholder="填写你使用的模型")
    api_key=st.text_input("API Key",type="password",help="仅本次运行使用，不会写入仓库。")
    st.caption("未配置模型时，可使用工作台的手动编辑、结构化管理与导出功能。")

tabs=st.tabs(["① 剧本与风格","② 分镜工作台","③ 角色与对白防串人","④ 图片确认","⑤ 视频提示词与 H3","⑥ 项目导出"])

def call_model(system,user):
    if not (api_base and model and api_key):
        st.warning("请先在左侧填写 API Base URL、模型名称和 API Key，或继续使用手动工作流。")
        return None
    try:
        import requests
        url=api_base.rstrip("/")+"/chat/completions"
        r=requests.post(url,headers={"Authorization":"Bearer "+api_key,"Content-Type":"application/json"},
          json={"model":model,"messages":[{"role":"system","content":system},{"role":"user","content":user}],"temperature":0.7},timeout=120)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    except Exception as e:
        st.error("模型请求失败："+str(e))
        return None

with tabs[0]:
    st.subheader("剧本输入")
    p["script"]=st.text_area("粘贴完整剧本",p["script"],height=260,placeholder="粘贴短剧剧本，保留角色名、对白和动作。")
    c1,c2=st.columns(2)
    with c1:
        if st.button("生成导演风格方案",type="primary",use_container_width=True):
            result=call_model("你是短剧导演。不得改写剧情、对白、商品信息。给出2-3套画面形式×导演感风格卡，每套包含画面形式、构图和镜头、色调和用光、表演和节奏。",p["script"])
            if result: st.session_state["style_options"]=result
    with c2:
        st.info("新剧本先确认一次风格定调。若用户已给风格或说“你定”，不重复询问。")
    if "style_options" in st.session_state: st.text_area("导演风格方案",st.session_state["style_options"],height=220)
    p["style"]=st.text_area("最终确认的导演风格",p["style"],height=100,placeholder="填写已确认的画面形式、构图、色调、表演节奏。")

with tabs[1]:
    st.subheader("分镜拆解")
    st.caption("默认每段最多15秒、每段9格；30秒通常分A/B两段。先生成生图提示词，确认后再进入图片环节。")
    if st.button("按剧本生成分镜草案",type="primary",disabled=not bool(p["script"].strip())):
        prompt=f"将以下剧本拆成每段最多15秒、每段9格的短剧分镜。总时长约{p['duration']}秒，画幅{p['ratio']}。保留全部剧情、原对白、商品信息，不得擅改。每格必须列：编号、时间、景别与画面、动作、台词/声音、前后镜头衔接、生图提示词。先输出分段分镜表，不要生成图片或视频。导演风格：{p['style']}。剧本：\n{p['script']}"
        result=call_model("你是严谨的短剧导演和分镜师。强调人物、服装、道具、空间与动作连续性。",prompt)
        if result: p["shots"]=result
    p["shots"]=st.text_area("分镜内容（可手动编辑）",p["shots"] if isinstance(p["shots"],str) else "",height=440,placeholder="生成后在此编辑；每段最多15秒，每段9格。")
    st.caption("提醒：生图提示词确认前不自动调用图片生成。")

with tabs[2]:
    st.subheader("角色库")
    if "char_rows" not in st.session_state: st.session_state.char_rows=[{"name":"","tag":"","look":""}]
    for i,row in enumerate(st.session_state.char_rows):
        a,b,c=st.columns([1,1,3])
        row["name"]=a.text_input("角色名",row["name"],key=f"cn{i}")
        row["tag"]=b.text_input("固定标签",row["tag"],key=f"ct{i}")
        row["look"]=c.text_input("可见特征/服装/位置",row["look"],key=f"cl{i}")
    if st.button("添加角色"): st.session_state.char_rows.append({"name":"","tag":"","look":""})
    if st.button("保存角色库"): p["characters"]=st.session_state.char_rows; st.success("角色库已保存")
    st.divider()
    st.subheader("逐句对白归属表")
    st.caption("每句对白明确说话角色/发声源、原句、口型目标；同框听者不对嘴。")
    if "dialogue_rows" not in st.session_state: st.session_state.dialogue_rows=[{"time":"","speaker":"","line":"","lip":"说话人对口型","listeners":""}]
    for i,row in enumerate(st.session_state.dialogue_rows):
        a,b=st.columns(2)
        row["time"]=a.text_input("时间",row["time"],key=f"dt{i}")
        row["speaker"]=b.text_input("说话角色/发声源",row["speaker"],key=f"ds{i}")
        row["line"]=st.text_input("原句（逐字保留）",row["line"],key=f"dl{i}")
        c,d=st.columns(2)
        row["lip"]=c.selectbox("口型目标",["说话人对口型","画外音/不显示口型","电话/电视发声源","齐声（剧本明确时）"],key=f"dp{i}")
        row["listeners"]=d.text_input("同框不对嘴角色",row["listeners"],key=f"di{i}")
    if st.button("添加对白行"): st.session_state.dialogue_rows.append({"time":"","speaker":"","line":"","lip":"说话人对口型","listeners":""})
    if st.button("保存对白表"): p["dialogues"]=st.session_state.dialogue_rows; st.success("对白归属表已保存")
    st.warning("输出前逐句检查漏句、换人、重复、提前张嘴、音色互换。提示词不能保证视频模型完全遵循。")

with tabs[3]:
    st.subheader("图片确认中心")
    st.write("上传用户自行生成的九宫格/参考图，或在明确授权后使用外部生图能力。本工作台不自动生图。")
    uploads=st.file_uploader("上传参考图（可多选）",type=["png","jpg","jpeg","webp"],accept_multiple_files=True)
    if uploads:
        cols=st.columns(3)
        for i,f in enumerate(uploads):
            with cols[i%3]:
                st.image(f,caption=f.name,use_container_width=True)
    st.checkbox("我已核对图片数量、顺序、人物服装、道具、动作衔接与光色",key="image_check")
    p["image_ok"]=st.session_state.get("image_check",False)
    if p["image_ok"]: st.success("图片确认状态：已确认")
    else: st.info("图片尚未确认。确认前不应进入最终视频提示词交付。")

with tabs[4]:
    st.subheader("逐段视频提示词")
    if not p["image_ok"]: st.warning("请先在「图片确认」页完成确认；你仍可在此编辑草稿，但最终 H3 交付需确认图片。")
    if st.button("按连续性规则生成视频提示词",type="primary",disabled=not bool(p["shots"])):
        prompt="根据分镜与角色对白表写逐段视频提示词。检查首镜、开头3秒、切镜、人物位置、视线、持物手、动作状态。每句对白标注时间、说话人、是否画内、是否看到嘴。听者不对嘴，画外音不让画内人物动嘴。不得修改原台词。\n分镜："+str(p["shots"])+"\n角色："+json.dumps(p["characters"],ensure_ascii=False)+"\n对白："+json.dumps(p["dialogues"],ensure_ascii=False)
        result=call_model("你是连续性导演。优先避免人物串位、对白串人和动作跳变。",prompt)
        if result: p["video_prompts"]=result
    p["video_prompts"]=st.text_area("视频提示词（逐段独立编辑）",p["video_prompts"],height=300)
    mode=st.selectbox("H3 模式",["Ref2VA（九宫格参考图）","T2VA（纯文本）","I2VA（独立首帧）","L2VA（独立尾帧）","FL2VA（首尾帧）"])
    if st.button("生成 H3 文本结构",disabled=not bool(p["video_prompts"])):
        if mode.startswith("Ref2VA"):
            p["h3"]="subject_definitions:\nsummary:\nretention_analysis:\ndetailed_description:\noverall_soundscape:\nnon_diegetic_music:\n\n"+p["video_prompts"]
        else:
            p["h3"]="integrated_multimodal_description:\n"+p["video_prompts"]+"\n\noverall_soundscape:\nnon_diegetic_music:"
    if p["h3"]:
        st.text_area("H3 文本交付",p["h3"],height=320)
        st.caption("H3 提示词已交付，未生成视频。")

with tabs[5]:
    st.subheader("项目保存与迁移")
    data=json.dumps(p,ensure_ascii=False,indent=2)
    st.download_button("下载项目 JSON",data=data,file_name="director_project.json",mime="application/json")
    md=f"# {p['name']}\n\n## 剧本\n{p['script']}\n\n## 导演风格\n{p['style']}\n\n## 分镜\n{p['shots']}\n\n## 视频提示词\n{p['video_prompts']}\n\n## H3\n{p['h3']}\n"
    st.download_button("导出项目 Markdown",data=md,file_name="director_project.md",mime="text/markdown")
    up=st.file_uploader("导入已有项目 JSON",type=["json"],key="project_import")
    if up and st.button("导入项目"):
        try: st.session_state.project=json.load(up); st.success("导入成功，请刷新页面查看")
        except Exception as e: st.error("导入失败："+str(e))
    st.info("跨电脑使用建议：每次完成项目后导出 JSON，在另一台电脑导入。Streamlit Cloud 的运行时文件不保证永久保存。")

st.divider()
st.caption("安全边界：本应用只负责剧本、分镜、连续性检查与 H3 文本整理；不调用视频生成工具、不提交视频渲染。")
