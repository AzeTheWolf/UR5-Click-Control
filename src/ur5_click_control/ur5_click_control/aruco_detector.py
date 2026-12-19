#!/usr/bin/env python
"""
Wykrywa znacznik ArUco na /image_raw i publikuje jego środek na /point
"""

import cv2
import rclpy
from cv_bridge import CvBridge
from geometry_msgs.msg import Point
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image

def create_detector(dict_name):
    aruco = cv2.aruco
    dict_id = getattr(aruco, dict_name)
    dict = aruco.getPredefinedDictionary(dict_id)

    if hasattr(aruco, 'ArucoDetector'):
        detector = aruco.ArucoDetector(dict, aruco.DetectorParameters())
        return detector.detectMarkers

    parameters = aruco.DetectorParameters_create()
    return lambda image: aruco.detectMarkers(image, dict, parameters=parameters)

class ArucoDetector(Node):
    def __init__(self):
        super().__init__('aruco_detector')
        dict_name = str(self.declare_parameter('dict_name', 'DICT_4X4_50').value)
        self.publish_period = float(self.declare_parameter('publish_period', 0.5).value)
        self.show_window = bool(self.declare_parameter('show_window', True).value)

        self.detect = create_detector(dict_name)
        self.bridge = CvBridge()
        self.last_publish_time = None
        self.window_name = "ArUco - znacznik powyżej / poniżej linii"

        self.point_publisher = self.create_publisher(Point, 'point', 10)
        self.create_subscription(
            Image,
            '/image_raw',
            self.image_callback,
            qos_profile_sensor_data
        )

        self.get_logger().info(f"Szukam znaczników: {dict_name}")

    def image_callback(self, msg):
        frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        height, width = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        corners, ids, _ = self.detect(gray)


        middle = height // 2

        self.render(frame, width, height)
        if ids is not None and len(ids) > 0:

            cv2.aruco.drawDetectedMarkers(frame, corners, ids)
            center = corners[0][0].mean(axis=0)
            cx, cy = float(center[0]), float(center[1])
            cv2.circle(frame, (int(cx), int(cy)), 8, (255, 0, 0), -1)
            self.get_logger().info(f"Wykryto: {int(cx), int(cy)}")

            side = "powyżej" if cy < middle / 2 else "poniżej"
            cv2.putText(frame,
                        f'ID {int(ids[0][0])}: {side} linii',
                        (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.8,
                        (0, 255, 0),
                        2
            )

            self.get_logger().info(f"Znacznik {side} środka")
            self.publish_point(cx, cy, height)

        if self.show_window:
            cv2.imshow(self.window_name, frame)
            cv2.waitKey(1)

    def publish_point(self, cx, cy, height):
        now = self.get_clock().now()
        if self.last_publish_time is not None:
            elapsed = (now - self.last_publish_time).nanoseconds / 1e9
            if elapsed < self.publish_period:
                return
        msg = Point()
        msg.x = cx
        msg.y = cy
        msg.z = float(height)
        self.point_publisher.publish(msg)
        self.last_publish_time = now

    def render(self, image, width, height):
        cv2.line(image, (0, height//2), (width, height//2), (0, 255, 255), 2)

def main(args=None):
    rclpy.init(args=args)
    node = ArucoDetector()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        cv2.destroyAllWindows()
        if rclpy.ok():
            rclpy.shutdown()

if __name__ == '__main__':
    main()