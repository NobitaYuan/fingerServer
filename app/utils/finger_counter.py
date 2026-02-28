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

        改进的判断逻辑：
        1. 比较拇指指尖(4)和拇指IP关节(3)到手腕(0)的距离
        2. 使用更严格的阈值
        """
        wrist = landmarks[0]
        thumb_tip = landmarks[4]
        thumb_ip = landmarks[3]

        # 计算到手腕的距离
        tip_to_wrist = ((thumb_tip.x - wrist.x)**2 + (thumb_tip.y - wrist.y)**2)**0.5
        ip_to_wrist = ((thumb_ip.x - wrist.x)**2 + (thumb_ip.y - wrist.y)**2)**0.5

        # 拇指伸出时，指尖应该明显比IP关节更远离手腕
        # 使用更严格的阈值 1.3（之前是 1.2）
        return tip_to_wrist > ip_to_wrist * 1.3

    @staticmethod
    def _is_finger_extended(landmarks: List[HandLandmark], finger_idx: int) -> bool:
        """
        判断其他手指是否伸直

        改进的判断逻辑：
        1. 检查指尖是否比PIP关节更远离手腕
        2. 检查指尖是否在MCP关节的外侧（防止弯曲手指误判）
        3. 使用更严格的阈值

        Args:
            landmarks: 手部关键点
            finger_idx: 手指索引 (1=食指, 2=中指, 3=无名指, 4=小指)

        Returns:
            手指是否伸直
        """
        # 获取该手指的关键点索引
        finger_indices = list(FingerCounter.FINGER_INDICES.values())[finger_idx]
        pip_idx = finger_indices[1]  # 第二关节 (PIP)
        tip_idx = finger_indices[3]  # 指尖 (TIP)
        mcp_idx = finger_indices[0]  # 指根 (MCP)

        wrist = landmarks[0]
        mcp = landmarks[mcp_idx]
        pip = landmarks[pip_idx]
        tip = landmarks[tip_idx]

        # 1. 计算到手腕的距离
        tip_to_wrist = ((tip.x - wrist.x)**2 + (tip.y - wrist.y)**2)**0.5
        pip_to_wrist = ((pip.x - wrist.x)**2 + (pip.y - wrist.y)**2)**0.5

        # 2. 检查指尖是否比PIP关节更远（基本条件）
        # 提高阈值从 1.1 到 1.25，更严格
        if tip_to_wrist <= pip_to_wrist * 1.25:
            return False

        # 3. 额外检查：指尖应该在MCP关节的外侧
        # 这可以防止手指弯曲时被误判为伸直
        # 计算指根到指尖和指根到PIP的向量
        mcp_to_tip_x = tip.x - mcp.x
        mcp_to_tip_y = tip.y - mcp.y
        mcp_to_pip_x = pip.x - mcp.x
        mcp_to_pip_y = pip.y - mcp.y

        # 如果指尖和PIP在MCP的同一侧，且指尖更远，说明手指伸直
        # 简化判断：检查指尖到MCP的距离是否大于PIP到MCP的距离
        mcp_to_tip_dist = (mcp_to_tip_x**2 + mcp_to_tip_y**2)**0.5
        mcp_to_pip_dist = (mcp_to_pip_x**2 + mcp_to_pip_y**2)**0.5

        return mcp_to_tip_dist > mcp_to_pip_dist * 1.2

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
