from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'ur5_click_control'

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml'))
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Ludwik Cichoń, Igor Dąbek',
    maintainer_email='ludwik.cichon@student.put.poznan.pl, igor.dabek@student.put.poznan.pl',
    description='Interfejs do sterowania ramieniem UR5 (klikniecie lub ArUco)',
    license='MIT',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'click_interface = ur5_click_control.click_interface:main',
            'ur5_controller = ur5_click_control.ur5_controller:main',
            'aruco_detector = ur5_click_control.aruco_detector:main',
        ],
    },
)
