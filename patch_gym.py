import numpy as np
import gym.envs.robotics.fetch_env as fetch_env
import gym.envs.robotics.utils as robotics_utils


def apply_gym_patches():

    def patched_env_setup(self, initial_qpos):
        for name, value in initial_qpos.items():
            try:
                self.sim.data.set_joint_qpos(name, value)
            except TypeError:
                addr = self.sim.model.get_joint_qpos_addr(name)
                self.sim.data.qpos[int(addr)] = value

        robotics_utils.reset_mocap_welds(self.sim)
        self.sim.forward()

        gripper_target = np.array([-0.498, 0.005, -0.431 + self.gripper_extra_height]) + self.sim.data.get_site_xpos(
            'robot0:grip')
        gripper_rotation = np.array([0., 0., 0., 0.])
        self.sim.data.set_mocap_pos('robot0:mocap', gripper_target)
        self.sim.data.set_mocap_quat('robot0:mocap', gripper_rotation)

        for i in range(10):
            self.sim.step()

        self.initial_gripper_xpos = self.sim.data.get_site_xpos('robot0:grip').copy()

        if self.has_object:
            self.height_offset = self.sim.data.get_site_xpos('object0')[2]
            self.initial_object_xpos = self.sim.data.get_site_xpos('object0').copy()

    fetch_env.FetchEnv._env_setup = patched_env_setup

    def patched_step_callback(self):
        if self.block_gripper:
            for joint in ['robot0:l_gripper_finger_joint', 'robot0:r_gripper_finger_joint']:
                try:
                    self.sim.data.set_joint_qpos(joint, 0.)
                except TypeError:
                    addr = self.sim.model.get_joint_qpos_addr(joint)
                    self.sim.data.qpos[int(addr)] = 0.
            self.sim.forward()

    fetch_env.FetchEnv._step_callback = patched_step_callback

    def patched_robot_get_obs(sim):
        if sim.data.qpos is not None and sim.model.joint_names:
            names = [n for n in sim.model.joint_names if n.startswith('robot')]
            qpos, qvel = [], []
            for name in names:
                try:
                    qpos.append(sim.data.get_joint_qpos(name))
                except TypeError:
                    addr = sim.model.get_joint_qpos_addr(name)
                    qpos.append(sim.data.qpos[int(addr)])
                try:
                    qvel.append(sim.data.get_joint_qvel(name))
                except TypeError:
                    addr = sim.model.get_joint_qvel_addr(name)
                    qvel.append(sim.data.qvel[int(addr)])
            return np.array(qpos).flatten(), np.array(qvel).flatten()
        return np.zeros(0), np.zeros(0)

    robotics_utils.robot_get_obs = patched_robot_get_obs