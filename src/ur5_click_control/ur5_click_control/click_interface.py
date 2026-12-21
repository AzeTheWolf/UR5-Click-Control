#!/usr/bin/env python3
"""
Okno OpenCV: kliknięcie publikuje punkt (x, y) w temacie /point
Pole Z przechowuje wysokość okna do obliczenia środka.
"""

import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge, CvBridgeError
from geometry_msgs.msg import Point
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image

class ClickInterface(Node):
    def __init__(self):
        super().__init__('click_interface')
        self.width = int(self.declare_parameter('window_width', 700).value)
        self.height = int(self.declare_parameter('window_height', 512).value)
        self.use_camera = bool(self.declare_parameter('use_camera_background', True).value)

        self.window_name = "UR5 - kliknij powyżej / poniżej linii"
        self.bridge = CvBridge()
        self.frame = None
        self.last_click = None

        self.point_publisher = self.create_publisher(Point, 'point', 10)

        if self.use_camera:
            self.create_subscription(
                Image,
                'image_raw',
                self.image_callback,
                qos_profile_sensor_data
            )

        cv2.namedWindow(self.window_name, cv2.WINDOW_AUTOSIZE)
        self.timer = self.create_timer(1.0 / 30.0, self.render)
        self.get_logger().info(f'Węzeł Uruchomiony. Okno {self.width}x{self.height}.'
                               'Kliknięcie powyżej środka -> ramię w górę, poniżej środka -> ramię w dół.')

    def image_callback(self, msg):
        try:
            self.frame = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
        except CvBridgeError as e:
            self.get_logger().error(f'Nastąpił błąd OpenCV przy odczytywaniu obrazu: {e}')
        except Exception as e:
            self.get_logger().error(f'Nastąpił nieoczekiwany błąd przy odczytywaniu obrazu: {e}')

    def render(self):
        if self.frame is not None:
            canvas = cv2.resize(self.frame, (self.width, self.height))
        else:
            canvas = np.zeros((self.height, self.width, 3), dtype=np.uint8)
            if self.use_camera:
                self.get_logger().warn('Brak obrazu z /image_raw', throttle_duration_sec=2.0)
                cv2.putText(canvas, 'Brak obrazu z /image_raw', (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

        middle = self.height // 2
        cv2.line(canvas, (0, middle), (self.width, middle), (0, 255, 255), 2)
        cv2.putText(canvas, "Ramie w gore", (20, middle - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(canvas, "Ramie w dol", (20, middle + 35), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 128, 255), 2)

        if self.last_click is not None:
            cv2.circle(canvas, self.last_click, 8, (255, 0, 255), -1)

        cv2.imshow(self.window_name, canvas)
        cv2.setMouseCallback(self.window_name, self.click_event)
        cv2.waitKey(1)

    def click_event(self, event, x, y, flags, param):
        if event != cv2.EVENT_LBUTTONDOWN:
            return

        self.last_click = (x,y)
        msg = Point()
        msg.x = float(x)
        msg.y = float(y)
        msg.z = float(self.height)

        self.point_publisher.publish(msg)

        side = "powyżej" if y < self.height / 2 else "poniżej"
        self.get_logger().info(f"Kliknięcie ({x}, {y}): {side} środka.")

def main(args=None):
    rclpy.init(args=args)
    node = ClickInterface()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        cv2.destroyAllWindows()
        if rclpy.ok:
            rclpy.shutdown()

if __name__ == '__main__':
    main()