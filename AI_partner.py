import streamlit as st
from openai import OpenAI
import json
from datetime import datetime
import os
from pathlib import Path

#保存会话
def save_session():
    if not st.session_state.messages:
        return
    if st.session_state.session_name:
            session_data = {
                "name": st.session_state.name,
                "character": st.session_state.character,
                "session_name": st.session_state.session_name,
                "messages": st.session_state.messages
            }
            data_path =  Path(__file__).parent / "sessions_data"
            if not data_path.exists():
                data_path.mkdir()
            with open(data_path / f"{st.session_state.session_name}.json", "w", encoding="utf-8") as f:
                json.dump(session_data, f, ensure_ascii=False, indent=4)

#创建会话名称
def create_session_name():
    return datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

#加载会话记录
def load_session():
    session_list = []
    data_path = Path(__file__).parent / "sessions_data"
    if data_path.exists():
        file_list = data_path.glob("*.json")
        for fill in file_list:
            session_list.append(fill.stem)
    session_list.sort(reverse=True)
    return session_list

def delete_history_session(session_name):
    file_path = Path(__file__).parent / "sessions_data" / f"{session_name}.json"
    if file_path.exists():
        file_path.unlink()
    if session_name == st.session_state.session_name:
        st.session_state.messages = []
        st.session_state.session_name = create_session_name()
        


#网页设置
st.set_page_config(
    page_title="AI智能伴侣",
    page_icon="🥵",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={}
)

#加载历史会话
def load_history_session(session_name):
    data_path = Path(__file__).parent / "sessions_data"
    fill_path = data_path / f"{session_name}.json"
    if data_path / f"{session_name}.json":
        with open(fill_path, "r", encoding="utf-8") as f:
            session_data = json.load(f)
            st.session_state.name = session_data["name"]
            st.session_state.character = session_data["character"]
            st.session_state.session_name = session_data["session_name"]
            st.session_state.messages = session_data["messages"]
            st.rerun()

#大标题
st.title("AI智能伴侣")


#初始化会话信息
if 'messages' not in st.session_state:
    st.session_state.messages = []

#初始化AI名称
if "name" not in st.session_state:
    st.session_state.name = ""

#初始化AI性格
if "character" not in st.session_state:
    st.session_state.character = ""

#会话名称
if "session_name" not in st.session_state:
    st.session_state.session_name = create_session_name()

#当前会话的名称
st.text(f"当前会话名称为: {st.session_state.session_name}")

#侧边栏
with st.sidebar:

    #保存会话
    st.subheader("会话管理")
    if st.button("新建会话",width="stretch",icon="📝"):
        save_session()

    #新建会话
        st.session_state.messages = []
        st.session_state.session_name = create_session_name()
        st.rerun()
    st.text("会话历史")

    #删除会话/加载会话
    session_list = load_session()
    for session in session_list:
        col1,col2 = st.columns([4,1])
        with col1:
            if st.button(session,key=f"load_{session}",width="stretch",icon="📄",type="primary" if session == st.session_state.session_name else "secondary"):
                load_history_session(session)
        with col2:
            if st.button("",key=f"delete_{session}",width="stretch",icon="❌️"):
                delete_history_session(session)
                st.rerun()
    #分隔线
    st.divider()
    #自定义选项            
    st.subheader("自定义选项")
    name = st.text_input("姓名",placeholder="请输入AI的名称",value=st.session_state.name)
    if name:
        st.session_state.name = name
    character = st.text_area("性格",placeholder="请输入AI的性格",value=st.session_state.character)
    if character:
        st.session_state.character = character


#聊天记录
for message in st.session_state.messages:
    st.chat_message(message["role"]).write(message["content"])

prompt = f"""
        你的名字是{st.session_state.name},现在是用户的真实伴侣,请完全带入伴侣的角色.
        规则:
            1.每次只回一条消息
            2.回复简短,跟微信聊天一样
            3.有需要的话允许使用emoji表情
            4.用符合伴侣性格的语言回复
            5.回复的内容必须严格符合伴侣的性格特征
            6.匹配用户的语言
            7.禁止任何场景和状态描述性文字
        性格特征:
            {st.session_state.character}
"""

print(prompt)

#AI模型接口
client = OpenAI(
    api_key = st.secrets["DEEPSEEK_API_KEY"],
    base_url="https://api.deepseek.com")

#输入框
user_input = st.chat_input("请输入内容")
if user_input:
    st.chat_message("user").write(user_input)
    #用户会话记录
    st.session_state.messages.append({"role": "user", "content": user_input})
    #模型调用
    response = client.chat.completions.create(
    model="deepseek-chat",
    messages=[
        {"role": "system","content": prompt},
        *st.session_state.messages
    ],
    stream=True
    )
    
    response_message = st.empty()
    #输出框
    full_response = ""
    for chunk in response:
        if chunk.choices[0].delta.content is not None:
            content = chunk.choices[0].delta.content
            full_response += content
            response_message.chat_message("assistant").write(full_response)
    #AI会话记录
    st.session_state.messages.append({"role": "assistant", "content": full_response})
    save_session()
    st.rerun()