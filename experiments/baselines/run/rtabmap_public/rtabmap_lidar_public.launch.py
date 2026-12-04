# Copy of ../rtabmap/rtabmap_lidar.launch.py for the public sequences: frame_id, cloud topic and deskewing
# as arguments (Odyssey: base_link, VBR: os_sensor; /ouster/points). Only guess_frame_id none is used.
# RTAB-Map 0.23.13 (ros-jazzy-rtabmap-ros, apt) LiDAR SLAM for the Summit bags: rtabmap_examples/lidar3d.launch.py
# with its default parameters, without the viewer, writing its database to `database_path`.
# Changes from the example, and why:
#   frame_id base_link        the robot's base;
#   no IMU                    the bag's TF puts imu_link = base_link but the IMU reads x and y reversed (yaw 180 deg):
#                             imu_to_tf would invert the gravity;
#   use_imu:=true             the example with its IMU: /imu/data relayed by imu_relay.py into frame imu_fixed, with
#                             base_link -> imu_fixed yaw 180 deg (the bag's mounting is wrong, see above); then, as in
#                             the example, imu_to_tf gives base_link_stabilized, the ICP guess and the deskewing frame;
#   guess_frame_id            '' (example default without IMU: ICP odometry alone) or 'odom' (the bag's wheel odometry
#                             as the ICP guess, the Summit's own odometry, as StrataSLAM gets it).
import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def setup(context):
    voxel = float(LaunchConfiguration("voxel_size").perform(context))
    guess = LaunchConfiguration("guess_frame_id").perform(context)
    guess = "" if guess == "none" else guess  # ros2 launch refuses an empty argument
    imu = LaunchConfiguration("use_imu").perform(context) == "true"
    if imu:
        guess = "base_link_stabilized"
    shared = {
        "use_sim_time": True,
        "frame_id": LaunchConfiguration("frame_id").perform(context),
        "qos": 1,
        "approx_sync": False,
        "wait_for_transform": 0.2,
        "Icp/PointToPlane": "true",
        "Icp/Iterations": "10",
        "Icp/VoxelSize": str(voxel),
        "Icp/Epsilon": "0.001",
        "Icp/PointToPlaneK": "20",
        "Icp/PointToPlaneRadius": "0",
        "Icp/MaxTranslation": "3",
        "Icp/MaxCorrespondenceDistance": str(voxel * 10.0),
        "Icp/Strategy": "1",
        "Icp/OutlierRatio": "0.7",
    }
    odom = {
        "expected_update_rate": 15.0,
        "deskewing": LaunchConfiguration("deskewing").perform(context) == "true",  # with the IMU the example deskews externally (lidar_deskewing)
        "odom_frame_id": "icp_odom",
        "guess_frame_id": guess,
        "deskewing_slerp": True,
        "Odom/ScanKeyFrameThr": "0.4",
        "OdomF2M/ScanSubtractRadius": str(voxel),
        "OdomF2M/ScanMaxSize": "15000",
        "OdomF2M/BundleAdjustment": "false",
        "Icp/CorrespondenceRatio": "0.01",
    }
    if imu:
        odom["wait_imu_to_init"] = True
    slam = {
        "subscribe_depth": False,
        "subscribe_rgb": False,
        "subscribe_odom_info": True,
        "subscribe_scan_cloud": True,
        "map_frame_id": "new_map",
        "odom_sensor_sync": True,
        "database_path": LaunchConfiguration("database_path").perform(context),
        "RGBD/ProximityMaxGraphDepth": "0",
        "RGBD/ProximityPathMaxNeighbors": "1",
        "RGBD/AngularUpdate": "0.05",
        "RGBD/LinearUpdate": "0.05",
        "RGBD/CreateOccupancyGrid": "false",
        "Mem/NotLinkedNodesKept": "false",
        "Mem/STMSize": "30",
        "Reg/Strategy": "1",
        "Icp/CorrespondenceRatio": "0.2",
        "subscribe_rgbd": False,
    }
    cloud = LaunchConfiguration("cloud").perform(context)
    remap = [("odom", "icp_odom"), ("imu", "/imu/fixed" if imu else "imu_not_used"), ("scan_cloud", cloud)]
    extra = []
    if imu:
        here = os.path.dirname(os.path.abspath(__file__))
        extra = [
            Node(package="tf2_ros", executable="static_transform_publisher", parameters=[{"use_sim_time": True}],
                 arguments=["--frame-id", "base_link", "--child-frame-id", "imu_fixed", "--yaw", "3.141592653589793"]),
            ExecuteProcess(cmd=["python3", os.path.join(here, "imu_relay.py"), "--ros-args", "-p", "use_sim_time:=true"],
                           output="screen"),
            Node(package="rtabmap_util", executable="imu_to_tf", output="screen",
                 parameters=[{"use_sim_time": True, "fixed_frame_id": "base_link_stabilized", "base_frame_id": "base_link",
                              "wait_for_transform_duration": 0.001}],
                 remappings=[("imu/data", "/imu/fixed")]),
            Node(package="rtabmap_util", executable="lidar_deskewing", output="screen",
                 parameters=[{"use_sim_time": True, "fixed_frame_id": "base_link_stabilized", "wait_for_transform": 0.2,
                              "slerp": True}],
                 remappings=[("input_cloud", "/front_laser/points")]),
        ]
    return extra + [
        Node(package="rtabmap_odom", executable="icp_odometry", output="screen", parameters=[shared, odom],
             remappings=remap),
        Node(package="rtabmap_slam", executable="rtabmap", output="screen", parameters=[shared, slam],
             remappings=remap, arguments=["-d"]),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("voxel_size", default_value="0.1"),
        DeclareLaunchArgument("frame_id", default_value="base_link"),
        DeclareLaunchArgument("cloud", default_value="/ouster/points"),
        DeclareLaunchArgument("deskewing", default_value="true"),
        DeclareLaunchArgument("guess_frame_id", default_value="none"),
        DeclareLaunchArgument("use_imu", default_value="false"),
        DeclareLaunchArgument("database_path", default_value="/tmp/rtabmap.db"),
        OpaqueFunction(function=setup),
    ])
