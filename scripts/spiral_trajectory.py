#!/usr/bin/env python
import math
import rospy
import intera_interface
from geometry_msgs.msg import Pose, Point, Quaternion


def generate_spiral_poses(
    center_x=0.65,
    center_y=0.0,
    start_z=0.25,
    end_z=0.50,
    start_radius=0.03,
    end_radius=0.18,
    turns=3.0,
    num_points=120,
):
    """Generate a 3D rising Archimedean spiral in Sawyer's /base frame."""
    poses = []
    # End-effector pointing straight down
    down_orientation = Quaternion(x=0.0, y=1.0, z=0.0, w=0.0)

    for i in range(num_points):
        u = float(i) / (num_points - 1)
        theta = 2.0 * math.pi * turns * u
        radius = start_radius + (end_radius - start_radius) * u

        x = center_x + radius * math.cos(theta)
        y = center_y + radius * math.sin(theta)
        z = start_z + (end_z - start_z) * u

        poses.append(Pose(position=Point(x=x, y=y, z=z), orientation=down_orientation))
    return poses


def interpolate_joints(j_start, j_end, steps):
    """Linearly interpolate joint dictionaries between two waypoints."""
    trajectory = []
    for s in range(1, steps + 1):
        alpha = float(s) / steps
        cmd = {
            name: j_start[name] + alpha * (j_end[name] - j_start[name])
            for name in j_start
        }
        trajectory.append(cmd)
    return trajectory


def main():
    rospy.init_node("sawyer_spiral_trajectory")

    rs = intera_interface.RobotEnable(intera_interface.CHECK_VERSION)
    if not rs.state().enabled:
        rospy.loginfo("Enabling robot...")
        rs.enable()

    limb = intera_interface.Limb("right")
    limb.set_joint_position_speed(0.3)

    rospy.loginfo("Moving to neutral pose...")
    limb.move_to_neutral()

    poses = generate_spiral_poses()
    joint_waypoints = []
    seed = limb.joint_angles()

    rospy.loginfo("Solving IK for %d spiral waypoints...", len(poses))
    for idx, pose in enumerate(poses):
        sol = limb.ik_request(pose, end_point="right_hand", joint_seed=seed)
        if sol:
            joint_waypoints.append(sol)
            seed = sol
        else:
            rospy.logwarn("IK failed at waypoint %d; skipping.", idx)

    if len(joint_waypoints) < 2:
        rospy.logerr("Too few valid IK solutions to execute spiral.")
        return

    rospy.loginfo("Moving to spiral start point...")
    limb.move_to_joint_positions(joint_waypoints[0], timeout=10.0)

    rospy.loginfo("Executing spiral trajectory (%d waypoints)...", len(joint_waypoints))
    rate = rospy.Rate(50)  # 50 Hz control loop
    substeps = 5           # Smooth interpolation between each IK waypoint

    for i in range(len(joint_waypoints) - 1):
        if rospy.is_shutdown():
            break
        for cmd in interpolate_joints(joint_waypoints[i], joint_waypoints[i + 1], substeps):
            if rospy.is_shutdown():
                break
            limb.set_joint_positions(cmd)
            rate.sleep()

    rospy.loginfo("Spiral trajectory complete.")


if __name__ == "__main__":
    main()
