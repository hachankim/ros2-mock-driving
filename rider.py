# 스캔 데이터를 읽어들여서 모의 주행하는 코드
import json
import numpy as np
import roslibpy
import time
import pymysql
import pandas as pd
ros = roslibpy.Ros(host='localhost', port=9090)
ros.run()
publisher = roslibpy.Topic(ros, '/turtle1/cmd_vel', 'geometry_msgs/Twist')
conn = pymysql.connect(host='localhost', user='root', password='0000', db='rosdb',charset='utf8')
cursor = conn.cursor()

def send_to_sql(ranges,action):
    ranges_json = json.dumps(ranges.tolist())
    sql = "insert into lidardata (ranges, action) values (%s,%s)"
    cursor.execute(sql, (ranges_json, action))
    conn.commit()

def scan_callback(msg):
    ranges = np.array(msg["ranges"])

    move_cmd = {'linear': {'x': 0.0, 'y': 0.0, 'z': 0.0},
                'angular': {'x': 0.0, 'y': 0.0, 'z': 0.0}}

    # LDS-02는 angle_increment = 1도 라고 가정
    front = np.r_[ranges[350:360], ranges[0:10]]
    left  = ranges[80:100]
    right = ranges[260:280]

    front_dist = np.mean(front)
    left_dist  = np.mean(left)
    right_dist = np.mean(right)

    # LDS-02의 안전거리 기준 예
    safe_dist = 0.5

    if front_dist < safe_dist:
        action = "turn_left" if left_dist > right_dist else "turn_right"
    else:
        action = "go_forward"

    if action == "turn_left":
        move_cmd['angular']['z'] = 1.0
    elif action == "turn_right":
        move_cmd['angular']['z'] = -1.0
    else:
        move_cmd['linear']['x'] = 1.0

    publisher.publish(roslibpy.Message(move_cmd))

    print("front:", round(front_dist, 2))
    print("left :", round(left_dist, 2))
    print("right:", round(right_dist, 2))
    print("action:", action)
    send_to_sql(ranges, action)

listener = roslibpy.Topic(ros, '/scan', 'sensor_msgs/LaserScan')
listener.subscribe(scan_callback)
try:
    while ros.is_connected:
        time.sleep(1)  # 프로그램이 종료되지 않도록 대기
except KeyboardInterrupt:
    ros.terminate()