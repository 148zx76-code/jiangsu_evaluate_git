import requests
import argparse

# WEBOT_API = "c7ca6cc0-00f4-4d44-830a-ba310e059e2e"    # 小龙
# WEBOT_API = "1327caf3-3094-4f0c-8b48-28ca8bfe79ee"    # 小牛
WEBOT_API = "a8943883-c1c3-4baa-a85c-91072c591a83"      # 小牛
# WEBOT_API = "360c2b58-6b4e-4ed5-8c5d-bfc3303d232e"      # 小龙

def push_text_webot(text):
    #return 0
    """发送文本消息到企业微信机器人"""
    send_url = f"https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key={WEBOT_API}"
    
    payload = {
        "msgtype": "text",
        "text": {
            "content": str(text)
        }
    }
    
    try:
        response = requests.post(send_url, json=payload)
        if response.status_code == 200:
            print("Text message sent successfully!")
            return 0
        else:
            print(f"Failed to send text. Status code: {response.status_code}, Response: {response.text}")
            return -1
    except Exception as e:
        print(f"Error sending text message: {str(e)}")
        return -2


def push_file_webot(filepath):
    #return 0
    """上传并发送文件到企业微信机器人"""
    upload_url = f"https://qyapi.weixin.qq.com/cgi-bin/webhook/upload_media?key={WEBOT_API}&type=file"
    
    try:
        # 1. 上传文件获取media_id
        with open(filepath, 'rb') as file:
            files = {'media': file}
            upload_resp = requests.post(upload_url, files=files)
        
        if upload_resp.status_code != 200:
            print(f"Upload failed. Status: {upload_resp.status_code}, Response: {upload_resp.text}")
            return -1
            
        upload_data = upload_resp.json()
        if upload_data.get('errcode') != 0:
            print(f"Upload API error: {upload_data.get('errmsg')}")
            return -2
            
        media_id = upload_data.get('media_id')
        if not media_id:
            print("No media_id found in response")
            return -3
        
        # 2. 发送文件
        send_url = f"https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key={WEBOT_API}"
        payload = {
            "msgtype": "file",
            "file": {"media_id": media_id}
        }
        
        send_resp = requests.post(send_url, json=payload)
        if send_resp.status_code == 200:
            print("File sent successfully!")
            return 0
        else:
            print(f"Send failed. Status: {send_resp.status_code}, Response: {send_resp.text}")
            return -4
            
    except Exception as e:
        print(f"Error sending file: {str(e)}")
        push_text_webot(f"Error sending file {filepath}: {str(e)}")
        return -5


if __name__=='__main__':
    parser = argparse.ArgumentParser(description='企业微信文件推送主程序')
    parser.add_argument('--file', '-f', default="none", help='文件路径', )
    parser.add_argument('--text', '-t', default="none", help='文件路径', )

    args = parser.parse_args()

    file = args.file
    text = args.text

    status1 = 0
    status2 = 0

    if file != "none":
        status1 = push_file_webot(file)

    if text != "none":
        status2 = push_text_webot(text)
    
    exit(status1+status2)
