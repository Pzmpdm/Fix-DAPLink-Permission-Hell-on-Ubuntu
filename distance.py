import cv2
import numpy as np
import math

# 1. 定义物理参数（单位：厘米和像素）
KNOWN_WIDTH = 5.0  # 实际边长 5cm
# 像素焦距计算： (60mm / 36mm) * 1280 像素 ≈ 2133
FOCAL_LENGTH_PX = 2133.3


def calibrate_focal_length():
    # --- 实验数据填在这里 ---
    # 这里的距离是你手动量好的真实距离 (cm)
    real_distances = np.array([40, 60])
    # 这里的像素是程序在对应距离下测得的 side_length (px)
    measured_pixels = np.array([108, 71.5])

    # 我们要拟合的是 D = k * (1/P) + b
    # 所以自变量是 1/P
    inv_pixels = 1.0 / measured_pixels

    # 使用 polyfit 进行 1 次多项式拟合 (线性拟合)
    coeffs = np.polyfit(inv_pixels, real_distances, 1)
    print(f"拟合完成！斜率 (k): {coeffs[0]:.2f}, 截距 (b): {coeffs[1]:.2f}")
    return coeffs


# 在主程序运行前，先得到拟合系数
K, B = calibrate_focal_length()


def find_black_square():
    cap = cv2.VideoCapture(0)  # 0为笔记本摄像头 1为iphone摄像头
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    if not cap.isOpened():
        print("无法打开摄像头")
        return

    V_MAX = 120
    S_MAX = 180
    S_MIN = 0
    MIN_AREA = 1500

    # 定义椭圆形核
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # HSV转换和去噪
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        hsv_blurred = cv2.GaussianBlur(hsv, (5, 5), 0)

        # 黑色掩膜
        lower_black = np.array([0, S_MIN, 0])
        upper_black = np.array([180, S_MAX, V_MAX])
        mask = cv2.inRange(hsv_blurred, lower_black, upper_black)

        # 形态学处理
        dilated_mask = cv2.dilate(mask, kernel, iterations=1)
        eroded_mask = cv2.erode(dilated_mask, kernel, iterations=1)

        # 寻找轮廓
        contours, _ = cv2.findContours(eroded_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < MIN_AREA:
                continue

            peri = cv2.arcLength(cnt, True)
            approx = cv2.approxPolyDP(cnt, 0.02 * peri, True)

            if len(approx) == 4 and cv2.isContourConvex(approx):
                # 计算四个角的余弦值（放宽阈值：0.2 -> 0.5）
                cosines = []
                for i in range(4):
                    p0 = approx[i][0]
                    p1 = approx[(i + 1) % 4][0]
                    p2 = approx[(i + 2) % 4][0]

                    v1 = (p0 - p1).astype(float)
                    v2 = (p2 - p1).astype(float)

                    norm1 = np.linalg.norm(v1)
                    norm2 = np.linalg.norm(v2)
                    if norm1 == 0 or norm2 == 0:
                        continue

                    cosine = np.abs(np.dot(v1, v2) / (norm1 * norm2))
                    cosines.append(cosine)

                # 原条件: max(cosines) < 0.2 → 新条件: max(cosines) < 0.5 (支持±45°)
                if cosines and max(cosines) < 0.5:
                    x, y, w, h = cv2.boundingRect(approx)
                    aspect_ratio = float(w) / h

                    if 0.85 <= aspect_ratio <= 1.15:
                        side_length = (w + h) / 2
                        distance_cm = K * (1.0 / side_length) + B

                        # 绘制结果
                        cv2.drawContours(frame, [approx], 0, (0, 255, 0), 3)
                        cv2.putText(frame, f"Side: {side_length:.2f}px", (x, y - 35),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                        cv2.putText(frame, f"Dist: {distance_cm:.2f} cm", (x, y - 10),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

        cv2.imshow('Distance Measurement', frame)
        cv2.imshow('Mask', eroded_mask)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    find_black_square()