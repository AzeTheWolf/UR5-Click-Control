#!/usr/bin/env python3
"""Zamienia punkty z /point na ruch ramienia UR5.

Punkt powyzej srodka obrazu -> ramie w gore (mode=lift)
                                albo obrot podstawy w lewo (mode=pan).
Punkt ponizej srodka        -> ramie w dol / obrot w prawo.
Komenda jest publikowana na
/scaled_joint_trajectory_controller/joint_trajectory.
"""
import rclpy
from builtin_interfaces.msg import Duration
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
        self.last_command_time = None

        self.create_subscription(JointState, '/joint_states', self.joint_state_callback, 10)
        self.create_subscription(Point, 'point', self.point_callback, 10)
        self.trajectory_publisher = self.create_publisher(JointTrajectory, topic, 10)

        self.get_logger().info(
            f'mode={self.mode} (staw {self.joint}), krok={self.step} rad, '
            f'czas ruchu={self.move_duration} s, temat={topic}')

    def joint_state_callback(self, msg):
        for name, position in zip(msg.name, msg.position):
            self.positions[name] = position
            
    def robot_busy(self):
        if self.last_command_time is None:
            return False
        elapsed = (self.get_clock().now() - self.last_command_time).nanoseconds / 1e9
        return elapsed < self.move_duration

    def point_callback(self, msg):
        if any(name not in self.positions for name in JOINT_NAMES):
            self.get_logger().warn(
                'Brak /joint_states - czy sterownik UR dziala?',
                throttle_duration_sec=2.0)
            return
        if self.robot_busy():
            self.get_logger().info('Robot w ruchu - pomijam komende',
                                   throttle_duration_sec=1.0)
            return
        
        height = msg.z if msg.z > 0.0 else self.window_height
        up = msg.y < height / 2.0
        current = self.positions[self.joint]
        
        if self.mode == 'lift':
            # mniejszy (bardziej ujemny) kat barku = ramie wyzej
            target = current - self.step if up else current + self.step
            target = min(max(target, self.lift_min), self.lift_max)
        else:
            target = current + self.step if up else current - self.step
            target = min(max(target, self.pan_min), self.pan_max)

        if abs(target - current) < 1e-3:
            self.get_logger().info('Osiagnieto limit ruchu w tym kierunku')
            return
        
        self.send_trajectory(target)
        direction = 'W GORE' if up else 'W DOL'
        self.get_logger().info(
            f'Punkt y={msg.y:.0f} (srodek {height / 2:.0f}) -> {direction}: '
            f'{self.joint} {current:.2f} -> {target:.2f} rad')
            
    def send_trajectory(self, target):
        point = JointTrajectoryPoint()
        point.positions = [
            target if name == self.joint else self.positions[name]
            for name in JOINT_NAMES
        ]
        point.velocities = [0.0] * len(JOINT_NAMES)
        seconds = int(self.move_duration)
        nanoseconds = int((self.move_duration - seconds) * 1e9)
        point.time_from_start = Duration(sec=seconds, nanosec=nanoseconds)

        trajectory = JointTrajectory()
        trajectory.joint_names = JOINT_NAMES
        trajectory.points = [point]
        self.trajectory_publisher.publish(trajectory)
        self.last_command_time = self.get_clock().now()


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
