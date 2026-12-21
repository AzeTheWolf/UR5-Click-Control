"""
Uruchamia caly projekt: kamera, wlasne node'y i sterownik UR (z RViz).

Przyklady:
  ros2 launch ur5_click_control ur5_click_control.launch.py
  ros2 launch ur5_click_control ur5_click_control.launch.py input:=aruco
  ros2 launch ur5_click_control ur5_click_control.launch.py ur_type:=ur5 mode:=pan
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, PythonExpression
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare

def generate_launch_description():
    ur_type = LaunchConfiguration('ur_type')
    robot_ip = LaunchConfiguration('robot_ip')
    launch_rviz = LaunchConfiguration('launch_rviz')
    launch_driver = LaunchConfiguration('launch_driver')
    use_camera = LaunchConfiguration('use_camera')
    input_mode = LaunchConfiguration('input')
    mode = LaunchConfiguration('mode')
    params_file = LaunchConfiguration('params_file')

    arguments = [
        DeclareLaunchArgument(
            'ur_type',
            default_value='ur5e',
            description='Model robota UR.'
        ),
        DeclareLaunchArgument(
            'robot_ip',
            default_value='192.168.56.101',
            description='Adres IP robota UR',
        ),
        DeclareLaunchArgument(
            'launch_rviz',
            default_value='true',
        ),
        DeclareLaunchArgument(
            'launch_driver',
            default_value='true',
            description="Czy uruchomić sterownik robota UR"
        ),
        DeclareLaunchArgument(
            'use_camera',
            default_value='true',
            description="Czy uruchomić usb_cam (wymagane dla input:=aruco)"
        ),
        DeclareLaunchArgument(
            'input',
            default_value='click',
            choices=['click', 'aruco'],
            description="Źródło komend"
        ),
        DeclareLaunchArgument(
            'mode',
            default_value='lift',
            description="Rodzaj ruchu",
            choices=['lift', 'pan']
        ),
        DeclareLaunchArgument(
            'params_file',
            default_value=PathJoinSubstitution([FindPackageShare('ur5_click_control'), 'config', 'params.yaml'])
        )
    ]

    is_click = IfCondition(PythonExpression(["'",input_mode,"' == 'click'"]))
    is_aruco = IfCondition(PythonExpression(["'",input_mode,"' == 'aruco'"]))

    camera = Node(
        package='usb_cam',
        executable='usb_cam_node_exe',
        name='usb_cam',
        output='screen',
        parameters=[params_file],
        condition=IfCondition(use_camera),
    )

    click_interface = Node(
        package='ur5_click_control',
        executable='click_interface',
        name='click_interface',
        output='screen',
        parameters=[params_file, {'use_camera_background': use_camera}],
        condition=is_click
    )

    aruco_detector = Node(
        package='ur5_click_control',
        executable='aruco_detector',
        name='aruco_detector',
        output='screen',
        parameters=[params_file],
        condition=is_aruco,
    )

    controlller = Node(
        package='ur5_click_control',
        executable='ur5_controller',
        name='ur5_controller',
        output='screen',
        parameters=[params_file, {'mode': mode}],
    )

    ur_driver = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([FindPackageShare('ur_robot_driver'), 'launch', 'ur_control.launch.py'])
        ),
        launch_arguments={
            'ur_type': ur_type,
            'robot_ip': robot_ip,
            'launch_rviz': launch_rviz,
        }.items(),
        condition=IfCondition(launch_driver),
    )

    return LaunchDescription(arguments + [
        camera,
        click_interface,
        aruco_detector,
        controlller,
        ur_driver
    ])
