import cv2
import numpy as np
import serial
import time

target_lost = True
lost_counter = 0
LOST_THRESHOLD = 5   # 连续多少帧没看到就判定丢失
error_angle = 0

cap = cv2.VideoCapture(1)
cap.set(cv2.CAP_PROP_FRAME_WIDTH,1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT,720)

ser = serial.Serial('COM8',115200)
time.sleep(2)

# 你的HSV阈值（换成你调好的）
H_MIN,S_MIN,V_MIN = 0, 0, 0
H_MAX,S_MAX,V_MAX = 180,154,150


def draw_dashed_line(img, pt1, pt2, color, thickness=1, dash=10):
    dist = int(np.hypot(pt2[0]-pt1[0], pt2[1]-pt1[1]))

    for i in range(0, dist, dash*2):

        r1 = i/dist
        r2 = min(i+dash, dist)/dist

        x1 = int(pt1[0] + (pt2[0]-pt1[0])*r1)
        y1 = int(pt1[1] + (pt2[1]-pt1[1])*r1)

        x2 = int(pt1[0] + (pt2[0]-pt1[0])*r2)
        y2 = int(pt1[1] + (pt2[1]-pt1[1])*r2)

        cv2.line(img,(x1,y1),(x2,y2),color,thickness)


#串口发出频率30Hz
last_send_time = 0
SEND_INTERVAL = 0.03   # 30Hz


while True:

    ret, frame = cap.read()
    if not ret:
        break

    h, w = frame.shape[:2]

    center_x = w // 2
    center_y = h // 2

    # ========================
    # 画虚线准星
    # ========================
    draw_dashed_line(frame,(center_x,0),(center_x,h),(0,255,0),1)
    draw_dashed_line(frame,(0,center_y),(w,center_y),(0,255,0),1)

    # ========================
    # 定义ROI区域
    # ========================
    roi_w = 300
    roi_h = 300

    x1 = center_x - roi_w//2
    y1 = center_y - roi_h//2
    x2 = center_x + roi_w//2
    y2 = center_y + roi_h//2

    # 画ROI框
    cv2.rectangle(frame,(x1,y1),(x2,y2),(0,255,255),2)

    # 裁剪ROI
    roi = frame[y1:y2, x1:x2]

    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)

    lower = np.array([H_MIN,S_MIN,V_MIN])
    upper = np.array([H_MAX,S_MAX,V_MAX])

    mask = cv2.inRange(hsv,lower,upper)

    mask = cv2.medianBlur(mask,5)

    contours,_ = cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)


    #这个变量记录这一帧是否找到合法目标。
    target_found = False
    best_angle = None

    for cnt in contours:

        area = cv2.contourArea(cnt)

        if area < 500:
            continue

        epsilon = 0.02 * cv2.arcLength(cnt,True)
        approx = cv2.approxPolyDP(cnt,epsilon,True)

        if len(approx) == 4:

            pts = approx.reshape(4,2)

            # ROI坐标转回全图坐标
            pts[:,0] += x1
            pts[:,1] += y1

            target_found = True
            lost_counter = 0

            # 找到最上面的两个点
            pts_sorted = pts[np.argsort(pts[:, 1])]
            p1, p2 = pts_sorted[:2]

            dx = p2[0] - p1[0]
            dy = p2[1] - p1[1]

            angle = np.degrees(np.arctan2(dy, dx))

            # 角度归一化到 -90~90
            if angle > 90:
                angle -= 180
            elif angle < -90:
                angle += 180

            best_angle = angle
            error_angle = angle

            # 画四边形
            if abs(angle) < 2:  # 允许2度误差
                color = (0, 255, 255)  # 黄色 = 已水平
            else:
                color = (0, 0, 255)  # 红色 = 未水平

            cv2.polylines(frame, [pts], True, color, 2)

            # 计算中心
            cx = int(np.mean(pts[:,0]))
            cy = int(np.mean(pts[:,1]))



            # 画中心点
            cv2.circle(frame,(cx,cy),6,(0,0,255),-1)

            # 误差线
            cv2.line(frame,(center_x,center_y),(cx,cy),(255,255,0),2)

            # PID误差

    if not target_found:
        lost_counter += 1

    if lost_counter > LOST_THRESHOLD:
        target_lost = True
    else:
        target_lost = False

    if target_lost:
        ser.write(b'e0\n')
        cv2.putText(frame, "TARGET LOST",
                    (30, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1, (0, 0, 255), 2)
    else:

        cv2.putText(frame, "TARGET LOCK",
                    (30, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1, (0, 255, 0), 2)

        send_angle = (error_angle * 100)
        message = f"e{error_angle:.2f}\n"
        ser.write(message.encode('utf-8'))
        print(message)

    if best_angle is not None:
        cv2.putText(frame, f"angle:{best_angle:.2f}",
                    (30, 80),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, (0, 0, 0), 2)

    cv2.putText(frame,
                f"error_angle:{error_angle:.2f}",
                (30, 120),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2)




#----------------------------------------------与下位机通信-------------------------------------------


    # ser.reset_input_buffer()
    # ser.reset_output_buffer()
    #

    #
    # ser.write(data_bytes)


    cv2.imshow("frame",frame)
    cv2.imshow("mask",mask)
    #
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break


cap.release()
cv2.destroyAllWindows()