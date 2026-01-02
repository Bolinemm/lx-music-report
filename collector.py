import requests
import psutil
import json
import time

# pyinstaller --onefile --windowed --icon="D:/正太.ico" E:\lx-music-info-collect\collector.py

def get_pids(s):
    pids = []
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            if s in proc.info['name']:
                pids.append(proc.info['pid'])
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass
    return pids


def lrc_trans_good(lyric: str) -> str:
    key_list = [
        '/', ' - ', '：', ':', '版权', '著作人', '著作权人', '翻唱', '翻录', '纯音乐',
        '酷我', '酷狗', '腾讯', 'QQ', '网易', '咪咕', '【', '】'
    ]
    ret = ""
    i_ly = lyric.split('\\n')
    for i in i_ly:
        try:
            text = i[11:]
            flag = True
            for key in key_list:
                if key in text:
                    flag = False
                    break
            if flag and text:
                ret += text + '；'
        except:
            pass
    return ret


if __name__ == '__main__':
    if len(get_pids('lx-lx-collector')) <= 2:
        with open("init.json", 'r', encoding='utf-8') as emm:
            init_dict = json.loads(emm.read())
        lrc_path = init_dict['path'] + "lx_lrc.json"
        pic_path = init_dict['path'] + "lx_pic.json"
        length_path = init_dict['path'] + "lx_length.json"
        log_path = init_dict['path'] + "lx_log.txt"
        time_s = lambda: time.strftime("%Y-%m-%d %X", time.localtime())
        with open(lrc_path, 'r', encoding='utf-8') as f:
            lrc_json = json.loads(f.read())
        with open(pic_path, 'r', encoding='utf-8') as ff:
            pic_json = json.loads(ff.read())
        with open(length_path, 'r', encoding='utf-8') as fff:
            length_json = json.loads(fff.read())

        sse_url = f"http://127.0.0.1:{init_dict['port']}/subscribe-player-status"
        sse_params = {
            'filter': 'status,name,singer,albumName,lyric,tlyric,lyricLineAllText,picUrl,duration'
        }
        sse_response = requests.get(sse_url, params=sse_params, stream=True)
        error_num = 0
        lrc_change_flag = 0
        pic_change_flag = 0
        length_change_flag = 0
        lrc_save_time = time.time()
        pic_save_time = time.time()
        length_save_time = time.time()
        log_update_time = time.time()
        while True:
            g = open(log_path, 'a', encoding='utf-8')
            state = 0
            cur_event = ""
            cur_data = ""
            cur_songname = ""
            cur_singer = ""
            try:
                for line in sse_response.iter_lines():
                    if line:
                        line = line.decode('utf-8')
                        if len(line) >= 7 and line[:7] == 'event: ':
                            state = 0
                            cur_event = line[7:]
                        elif len(line) >= 6 and line[:6] == 'data: ':
                            state = 1
                            if cur_event == 'duration':
                                cur_data = line[6:]
                            else:
                                cur_data = line[6:][1:-1]
                        if state == 1:
                            # if cur_event not in ['lyric', 'tlyric', 'picUrl']:
                            #     if cur_event == 'lyricLineAllText':
                            #         print(f'{time_s()} - lyric: ' + cur_data.replace("\\n", ' ^ '))
                            #     else:
                            #         print(f'{time_s()} - {cur_event}: {cur_data}')
                            if cur_event not in ['lyricLineAllText', 'lyric', 'tlyric', 'picUrl', 'duration']:
                                g.write(f'{int(time.time())} - {cur_event}: {cur_data}\n')

                            if cur_event == 'name':
                                cur_songname = cur_data
                            if cur_event == 'singer':
                                cur_singer = cur_data
                            if lrc_change_flag == 0 and cur_event == 'lyric' \
                            and cur_data and (cur_songname + '\n' + cur_singer) not in list(lrc_json.keys()):
                                lrc_json[cur_songname + '\n' + cur_singer] = lrc_trans_good(cur_data)
                                lrc_change_flag = 2
                            if lrc_change_flag == 0 and cur_event == 'tlyric' \
                            and cur_data and (cur_songname + '\n' + cur_singer + '\n' + 'translation') not in list(lrc_json.keys()):
                                lrc_json[cur_songname + '\n' + cur_singer + '\n' + 'translation'] = lrc_trans_good(cur_data)
                                lrc_change_flag = 2
                            if pic_change_flag == 0 and cur_event == 'picUrl' \
                            and cur_data and (cur_songname + '\n' + cur_singer) not in list(pic_json.keys()):
                                pic_json[cur_songname + '\n' + cur_singer] = cur_data
                                pic_change_flag = 2
                            if length_change_flag == 0 and cur_event == 'duration' \
                            and cur_data != '0' and (cur_songname + '\n' + cur_singer) not in list(length_json.keys()):
                                length_json[cur_songname + '\n' + cur_singer] = cur_data
                                length_change_flag = 2

                            if lrc_change_flag == 0 and time.time() - lrc_save_time >= 1800:
                                lrc_change_flag = 1
                            if pic_change_flag == 0 and time.time() - pic_save_time >= 1800:
                                pic_change_flag = 1
                            if length_change_flag == 0 and time.time() - length_save_time >= 1800:
                                length_change_flag = 1

                            if lrc_change_flag == 2 and time.time() - lrc_save_time >= 5:
                                lrc_change_flag = 1
                            if pic_change_flag == 2 and time.time() - pic_save_time >= 5:
                                pic_change_flag = 1
                            if length_change_flag == 2 and time.time() - length_save_time >= 5:
                                length_change_flag = 1

                            if lrc_change_flag == 1:
                                with open(lrc_path, 'w', encoding='utf-8') as h:
                                    h.write(json.dumps(lrc_json, indent=4, ensure_ascii=False))
                                #print(f'{time_s()} - $fileSave: 歌词存储已更新')
                                lrc_save_time = time.time()
                                lrc_change_flag = 0
                            if pic_change_flag == 1:
                                with open(pic_path, 'w', encoding='utf-8') as hh:
                                    hh.write(json.dumps(pic_json, indent=4, ensure_ascii=False))
                                #print(f'{time_s()} - $fileSave: 封面存储已更新')
                                pic_save_time = time.time()
                                pic_change_flag = 0
                            if length_change_flag == 1:
                                with open(length_path, 'w', encoding='utf-8') as hh:
                                    hh.write(json.dumps(length_json, indent=4, ensure_ascii=False))
                                #print(f'{time_s()} - $fileSave: 时长存储已更新')
                                length_save_time = time.time()
                                length_change_flag = 0

                            if time.time() - log_update_time >= 600:
                                g.close()
                                g = open(log_path, 'a', encoding='utf-8')
                                log_update_time = time.time()
            except:
                if not get_pids('lx-music') or error_num >= 10:
                    #print(f'{time_s()} - $ProgramEnd')
                    g.write(f'{int(time.time())} - $ProgramEnd\n')
                    g.close()
                    break
                #print(f'{time_s()} - $ConnectError')
                g.write(f'{int(time.time())} - $ConnectError\n')
                error_num += 1