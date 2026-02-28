"""
手指计数工具 - 基于手部关键点计算伸出的手指数量
"""

from typing import List, Tuple
from app.api.schemas import HandLandmark


class FingerCounter:
    """手指计数器"""

    # 手指关键点索引
    FINGER_INDICES = {
        'thumb': [1, 2, 3, 4],      # 拇指
        'index': [5, 6, 7, 8],      # 食指
        'middle': [9, 10, 11, 12],  # 中指
        'ring': [13, 14, 15, 16],   # 无名指
        'pinky': [17, 18, 19, 20]   # 小指
    }

    # 指尖索引
    FINGER_TIPS = [4, 8, 12, 16, 20]
    # 指根索引（用于判断手指是否伸直）
    FINGER_PIPS = [3, 6, 10, 14, 18]
    # 手掌关键点
    PALM_INDICES = [0, 5, 9, 13, 17]

    @staticmethod
    def count_extended_fingers(landmarks: List[HandLandmark]) -> int:
        """
        计算伸出的手指数量

        Args:
            landmarks: 21个手部关键点

        Returns:
            伸出的手指数量 (0-5)
        """
        extended = []

        # 1. 判断拇指是否伸出
        extended.append(FingerCounter._is_thumb_extended(landmarks))

        # 2-5. 判断其他四指是否伸出
        for finger_idx in [1, 2, 3, 4]:  # 食指、中指、无名指、小指
            extended.append(FingerCounter._is_finger_extended(landmarks, finger_idx))

        return sum(extended)

    @staticmethod
    def get_extended_fingers_list(landmarks: List[HandLandmark]) -> List[bool]:
        """
        获取每个手指是否伸出的列表

        Returns:
            [拇指, 食指, 中指, 无名指, 小指] 是否伸出
        """
        extended = []

        # 拇指
        extended.append(FingerCounter._is_thumb_extended(landmarks))

        # 其他四指
        for finger_idx in [1, 2, 3, 4]:
            extended.append(FingerCounter._is_finger_extended(landmarks, finger_idx))

        return extended

    @staticmethod
    def _is_thumb_extended(landmarks: List[HandLandmark]) -> bool:
        """
        判断拇指是否伸出

        拇指判断逻辑：
        - 比较指尖(4)和指根(2)到手腕(0)的距离
        - 如果指尖距离更远，说明拇指伸出
        """
        wrist = landmarks[0]
        thumb_tip = landmarks[4]
        thumb_mcp = landmarks[2]

        # 计算距离（使用x, y坐标）
        tip_to_wrist = ((thumb_tip.x - wrist.x)**2 + (thumb_tip.y - wrist.y)**2)**0.5
        mcp_to_wrist = ((thumb_mcp.x - wrist.x)**2 + (thumb_mcp.y - wrist.y)**2)**0.5

        # 拇指伸出时，指尖到手腕的距离应该明显大于指根到手腕的距离
        return tip_to_wrist > mcp_to_wrist * 1.2

    @staticmethod
    def _is_finger_extended(landmarks: List[HandLandmark], finger_idx: int) -> bool:
        """
        判断其他手指是否伸直

        Args:
            landmarks: 手部关键点
            finger_idx: 手指索引 (1=食指, 2=中指, 3=无名指, 4=小指)

        Returns:
            手指是否伸直
        """
        # 获取该手指的关键点索引
        finger_indices = list(FingerCounter.FINGER_INDICES.values())[finger_idx]
        pip_idx = finger_indices[1]  # 第二关节
        tip_idx = finger_indices[3]  # 指尖
        mcp_idx = finger_indices[0]  # 指根

        # 使用手腕(0)和指根(mcp)作为基准
        wrist = landmarks[0]
        mcp = landmarks[mcp_idx]
        pip = landmarks[pip_idx]
        tip = landmarks[tip_idx]

        # 计算到手腕的距离
        tip_dist = ((tip.x - wrist.x)**2 + (tip.y - wrist.y)**2)**0.5
        pip_dist = ((pip.x - wrist.x)**2 + (pip.y - wrist.y)**2)**0.5

        # 如果指尖距离明显大于第二关节距离，说明手指伸直
        return tip_dist > pip_dist * 1.1

    @staticmethod
    def get_gesture_name(landmarks: List[HandLandmark]) -> str:
        """
        根据伸出的手指返回手势名称

        Returns:
            手势名称，如 "One_Finger", "Two_Fingers", ..., "Five_Fingers"
        """
        count = FingerCounter.count_extended_fingers(landmarks)
        extended_list = FingerCounter.get_extended_fingers_list(landmarks)

        if count == 0:
            return "Closed_Fist"

        # 特殊手势判断
        if count == 1:
            if extended_list[0]:  # 只有拇指
                return "Thumb_Only"
            elif extended_list[1]:  # 只有食指
                return "Pointing_Up"
            else:
                return "One_Finger"

        if count == 2:
            if extended_list[1] and extended_list[2]:  # 食指 + 中指
                return "Victory"
            elif extended_list[0] and extended_list[4]:  # 拇指 + 小指
                return "ILoveYou"
            else:
                return "Two_Fingers"

        if count == 3:
            if extended_list[0] and extended_list[1] and extended_list[2]:  # 拇指 + 食指 + 中指
                return "Three_Fingers_OK_Ready"
            else:
                return "Three_Fingers"

        if count == 4:
            return "Four_Fingers"

        if count == 5:
            return "Open_Palm"

        return f"Count_{count}"


# 测试代码
if __name__ == '__main__':
    # 测试张开手掌（5指）
    print("测试手指计数器...")
    # 实际使用时传入真实的手部关键点数据
