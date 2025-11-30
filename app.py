from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit, join_room, leave_room
import json
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app, cors_allowed_origins="*")

# 存储在线用户信息
online_users = {}
# 聊天房间名
chat_room = 'general_chat'

# 读取配置文件
def load_config():
    if os.path.exists('config.json'):
        with open('config.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    return {'servers': ['http://localhost:5000']}

# 保存配置文件
def save_config(config):
    with open('config.json', 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

# 登录页面
@app.route('/')
def login():
    config = load_config()
    return render_template('login.html', servers=config['servers'])

# 验证昵称是否已存在
@app.route('/check_nickname', methods=['POST'])
def check_nickname():
    nickname = request.json.get('nickname')
    if nickname in online_users:
        return jsonify({'exists': True})
    return jsonify({'exists': False})

# 聊天室页面
@app.route('/chat')
def chat():
    nickname = request.args.get('nickname')
    if not nickname:
        return redirect('/')
    return render_template('chat.html', nickname=nickname)

# WebSocket 事件处理
@socketio.on('connect')
def handle_connect():
    print('客户端已连接')

@socketio.on('join')
def handle_join(data):
    nickname = data['nickname']
    # 检查昵称是否已存在
    if nickname in online_users:
        emit('join_error', {'message': '昵称已存在，请选择其他昵称'})
        return
    
    # 加入房间
    join_room(chat_room)
    # 记录用户信息
    online_users[nickname] = request.sid
    
    # 发送欢迎消息
    welcome_message = f'欢迎 {nickname} 加入聊天室！'
    emit('user_joined', {'message': welcome_message, 'nickname': '系统'}, room=chat_room)
    
    # 更新在线用户列表
    emit('update_users', {'users': list(online_users.keys())}, room=chat_room)
    
    print(f'{nickname} 加入了聊天室')

@socketio.on('disconnect')
def handle_disconnect():
    # 查找断开连接的用户
    for nickname, sid in online_users.items():
        if sid == request.sid:
            # 从在线用户列表中删除
            del online_users[nickname]
            # 发送离开消息
            leave_message = f'{nickname} 离开了聊天室'
            emit('user_left', {'message': leave_message, 'nickname': '系统'}, room=chat_room)
            # 更新在线用户列表
            emit('update_users', {'users': list(online_users.keys())}, room=chat_room)
            print(f'{nickname} 离开了聊天室')
            break

@socketio.on('send_message')
def handle_message(data):
    nickname = data['nickname']
    message = data['message']
    
    # 处理@命令
    if message.startswith('@电影') and len(message) > 3:
        # 电影命令处理，添加URL解析功能
        movie_url = message[3:].strip()
        # 使用解析地址对电影URL进行解析
        parsed_url = f'https://jx.m3u8.tv/jiexi/?url={movie_url}'
        emit('new_message', {
            'nickname': nickname,
            'message': f'[电影链接] {movie_url}',
            'type': 'movie',
            'movie_url': movie_url,
            'parsed_url': parsed_url
        }, room=chat_room)
    elif message.startswith('@川小农'):
        # AI对话命令处理（后续实现）
        query = message[4:].strip()
        emit('new_message', {
            'nickname': nickname,
            'message': f'[AI对话] {query}',
            'type': 'ai_query',
            'ai_response': '我是川小农AI助手，功能开发中...'
        }, room=chat_room)
    else:
        # 普通消息
        emit('new_message', {
            'nickname': nickname,
            'message': message,
            'type': 'normal'
        }, room=chat_room)

@socketio.on('typing')
def handle_typing(data):
    # 广播用户正在输入的状态
    emit('typing', {'nickname': data['nickname']}, room=chat_room, skip_sid=request.sid)

@socketio.on('stop_typing')
def handle_stop_typing(data):
    # 停止正在输入的状态广播（可以扩展实现）
    pass

@socketio.on('leave')
def handle_leave(data):
    nickname = data['nickname']
    if nickname in online_users:
        del online_users[nickname]
        leave_room(chat_room)
        # 发送离开消息
        leave_message = f'{nickname} 离开了聊天室'
        emit('user_left', {'message': leave_message, 'nickname': '系统'}, room=chat_room)
        # 更新在线用户列表
        emit('update_users', {'users': list(online_users.keys())}, room=chat_room)
        print(f'{nickname} 主动离开了聊天室')

# 重定向辅助函数
def redirect(url):
    from flask import redirect as flask_redirect
    return flask_redirect(url)

if __name__ == '__main__':
    # 初始化配置文件
    if not os.path.exists('config.json'):
        default_config = {'servers': ['http://localhost:5000']}
        save_config(default_config)
    
    # 获取本地IP地址
    import socket
    hostname = socket.gethostname()
    local_ip = socket.gethostbyname(hostname)
    
    print(f'服务器启动在: http://localhost:5000')
    print(f'局域网访问地址: http://{local_ip}:5000')
    
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)