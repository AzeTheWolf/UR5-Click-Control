#!/usr/bin/env python3
"""Zamienia punkty z /point na ruch ramienia UR5.

Punkt powyzej srodka obrazu -> ramie w gore (mode=lift)
                                albo obrot podstawy w lewo (mode=pan).
Punkt ponizej srodka        -> ramie w dol / obrot w prawo.
Komenda jest publikowana na
/scaled_joint_trajectory_controller/joint_trajectory.
"""
import rclpy
from geometry_msgs.msg import Point
from rclpy.node import Node
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

JOINT_NAMES = [
    'shoulder_pan_joint',
    'shoulder_lift_joint',
    'elbow_joint',
    'wrist_1_joint',
    'wrist_2_joint',
    'wrist_3_joint',
]


class UR5Controller(Node):
    def __init__(self):
        super().__init__('ur5_controller')
        self.mode = str(self.declare_parameter('mode', 'lift').value)
        self.step = float(self.declare_parameter('step', 0.2).value)
        self.move_duration = float(self.declare_parameter('move_duration', 2.0).value)
        self.window_height = float(self.declare_parameter('window_height', 512).value)
        # shoulder_lift: -1.57 rad = ramie pionowo w gore, 0.0 = poziomo
        self.lift_min = float(self.declare_parameter('lift_min', -1.57).value)
        self.lift_max = float(self.declare_parameter('lift_max', 0.0).value)
        self.pan_min = float(self.declare_parameter('pan_min', -3.14).value)
        self.pan_max = float(self.declare_parameter('pan_max', 3.14).value)
        topic = str(self.declare_parameter(
            'trajectory_topic',
            '/scaled_joint_trajectory_controller/joint_trajectory').value)

        if self.mode not in ('lift', 'pan'):
            self.get_logger().error(f'Nieznany mode="{self.mode}", uzywam "lift"')
            self.mode = 'lift'
        self.joint = 'shoulder_lift_joint' if self.mode == 'lift' else 'shoulder_pan_joint'

        self.positions = {}

        self.create_subscription(JointState, '/joint_states', self.joint_state_callback, 10)
        self.create_subscription(Point, 'point', self.point_callback, 10)
        self.trajectory_publisher = self.create_publisher(JointTrajectory, topic, 10)

        self.get_logger().info(
            f'mode={self.mode} (staw {self.joint}), krok={self.step} rad, '
            f'czas ruchu={self.move_duration} s, temat={topic}')

    def joint_state_callback(self, msg):
        for name, position in zip(msg.name, msg.position):
            self.positions[name] = position

    def point_callback(self, msg):
        height = msg.z if msg.z > 0.0 else self.window_height
        up = msg.y < height / 2.0
        direction = 'W GORE' if up else 'W DOL'
        self.get_logger().info(
            f'Punkt y={msg.y:.0f} (srodek {height / 2:.0f}) -> {direction} '
            f'(wysylanie trajektorii -> dorobie jeszcze dzisiaj po przerwie)')


def main(args=None):
    rclpy.init(args=args)
    node = UR5Controller()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
