from setuptools import setup

setup(
    name='relay_bridge', version='1.0.0', packages=['relay_bridge'],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/relay_bridge']),
        ('share/relay_bridge', ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Relay Lab', maintainer_email='example@example.invalid',
    description='ROS 2 bridge for the two Webots controllers', license='MIT',
    entry_points={'console_scripts': ['relay_bridge = relay_bridge.main:main']},
)
