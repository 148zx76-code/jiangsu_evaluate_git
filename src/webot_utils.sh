#!/bin/bash
# -*- encoding: utf-8 -*-
# Created on 2025/03/10 16:45:31

# @author: BOJUN WANG

# 封装发送 markdown
send_markdown() {
    local content="$1"
    local webot_root="https://qyapi.weixin.qq.com/cgi-bin/webhook"
    local webot_key="$2"
    local webot_api="$webot_root/send?key=$webot_key"
    local json_content
    json_content=$(echo -e "$content" | jq -Rs '.')
    curl -s -m 10 \
        -H "Content-Type: application/json" \
        -d "{\"msgtype\": \"markdown\", \"markdown\": {\"content\": $json_content}}" \
        "$webot_api" > /dev/null
}

# 封装发送文件
send_file() {
    local file="$1"
    local webot_root="https://qyapi.weixin.qq.com/cgi-bin/webhook"
    local webot_key="$2"
    local webot_api="$webot_root/send?key=$webot_key"
    local webot_media="$webot_root/upload_media?key=$webot_key&type=file"
    local media_id
    local current=$(date -u -d "8 hours" +"%Y-%m-%d %H:%M:%S")

    if [[ ! -f "$file" ]]; then
        content="[$current] ERROR: File $file not found!"
        send_markdown "$content" "$webot_key"
        return 1
    fi

    media_id=$(curl -s -F "media=@${file}" "$webot_media" | jq -r '.media_id')

    if [[ "$media_id" == "null" || -z "$media_id" ]]; then
        echo "[$current] ERROR: Failed to upload file $file"
        return 1
    fi
    curl -s -m 10 \
        -H "Content-Type: application/json" \
        -d "{\"msgtype\": \"file\", \"file\": {\"media_id\": \"$media_id\"}}" \
        "$webot_api" > /dev/null

    return 0
}

push_webot() {
    local webot_root="https://qyapi.weixin.qq.com/cgi-bin/webhook"
    local webot_key="$1"
    local message="$2"
    local filepath="$3"
    local webot_api="$webot_root/send?key=$webot_key"
    local current=$(date -u -d "8 hours" +"%Y-%m-%d %H:%M:%S")
    local content=""

    # 情况 1：message + filepath
    if [[ -n "$message" && -n "$filepath" ]]; then
        if [[ ! -f "$filepath" ]]; then
            content="[$current] ERROR: File $filepath not found!"
	    send_markdown "$content" "$webot_key"
	    return 1
        else
            local match=$(grep -E "$message" "$filepath")
            if [[ -z "$match" ]]; then
                echo "[$current] WARNING: No matching lines in $filepath"
		return 1
            else
		content="**日志文件: $(basename "$filepath")** \n \`\`\`\n"$match"\n\`\`\`"
		send_markdown "$content" "$webot_key"
		return 0
            fi
        fi

    # 情况 2：无 message，有 filepath → 直接推送文件
    elif [[ -z "$message" && -n "$filepath" ]]; then
	send_file "$filepath" "$webot_key"
	return 0

    # 情况 3：有 message，无 filepath
    elif [[ -n "$message" && -z "$filepath" ]]; then
	send_markdown "$message" "$webot_key"
	return 0

    else
        echo "[$current] ERROR: No message or filepath provided!"
        return 1
    fi

    return 0
}


push_runlogs() {
    local webot_key="8bb61573-763e-4479-a696-f0fe60089561"
    local message1='(\[SUCCESS\]|SUCCESS -)'
    local message2='(ERROR -|\[ERROR!!\]|^ERROR)'
    local filepath="$1"

    push_webot "$webot_key" "$message1" "$filepath"

    if push_webot "$webot_key" "$message2" "$filepath"; then
        send_file "$filepath" "$webot_key"
    fi	

    return 0
}
