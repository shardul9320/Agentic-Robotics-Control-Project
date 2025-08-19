# agent_core/sim_robot_actions.py
import sys
import time
import logging
import math 

# Configure logging for this module
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- IMPORTANT: Import ZMQ Remote API Client ---
try:
    from src.coppeliasim_zmqremoteapi_client import RemoteAPIClient
except ImportError as e:
    logger.error(f"Failed to import RemoteAPIClient from src.coppeliasim_zmqremoteapi_client: {e}")
    logger.error("Please ensure BOTH the 'zmqRemoteApi' folder AND the 'src' folder are correctly copied into 'agent_core' at the same level.")
    sys.exit(1) 

class CoppeliaSimRobot:
    def __init__(self):
        self.client = None 
        self.sim = None    
        self.joint_handles = {} 
        self.connected = False
        self.connect() 

    def connect(self):
        logger.info('Attempting to connect to CoppeliaSim ZMQ Remote API...')
        time.sleep(5.0) # Give 5 seconds for CoppeliaSim to fully load/start (user manually clicks Play)
        try:
            self.client = RemoteAPIClient() 
            self.sim = self.client.getObject('sim') # Access 'sim' object directly from client
            
            self.sim.getSimulationTime() 

            logger.info('Successfully connected to CoppeliaSim ZMQ Remote API server!')
            self.connected = True
            
            # --- Get handles for all 7 KUKA LBR iiwa joints ONLY ---
            try:
                self.logical_to_sim_paths = {
                    'KUKA_joint1': '/LBRiiwa14R820/joint', 
                    'KUKA_joint2': '/LBRiiwa14R820/link2_resp/joint',
                    'KUKA_joint3': '/LBRiiwa14R820/link3_resp/joint',
                    'KUKA_joint4': '/LBRiiwa14R820/link4_resp/joint', 
                    'KUKA_joint5': '/LBRiiwa14R820/link5_resp/joint', 
                    'KUKA_joint6': '/LBRiiwa14R820/link6_resp/joint', 
                    'KUKA_joint7': '/LBRiiwa14R820/link7_resp/joint',
                }
                
                all_handles_found = True
                for logical_name, sim_path in self.logical_to_sim_paths.items():
                    try:
                        handle = self.sim.getObject(sim_path) 
                        if handle == -1: 
                             raise Exception(f"Joint handle not found: {sim_path}")
                        self.joint_handles[logical_name] = handle 
                        logger.info(f"Acquired handle for {logical_name} at path: {sim_path}")
                    except Exception as e:
                        logger.warning(f"Failed to get handle for {logical_name} (path: {sim_path}). Error: {e}. Please double-check the exact joint names in your CoppeliaSim scene hierarchy for the KUKA LBR iiwa model.")
                        all_handles_found = False
                
                if not all_handles_found:
                    logger.error("Not all required KUKA LBR iiwa joint handles were found. Connection considered partial/failed.")
                    self.disconnect()
                    return False

                return True

            except Exception as e:
                logger.error(f"Failed to acquire essential handles: {e}. Double-check object names, hierarchy, and their existence in CoppeliaSim.")
                logger.error("The error occurred during joint handle acquisition.")
                self.disconnect()
                return False

        except Exception as e:
            logger.error(f'Failed to connect to CoppeliaSim ZMQ Remote API server: {e}. Ensure CoppeliaSim is running and simulation playing (green button)? Error during connection/initial setup: {e}')
            self.connected = False
            return False

    def disconnect(self):
        if self.connected and self.client:
            self.client = None
            self.sim = None
            logger.info('Disconnected from CoppeliaSim (ZMQ client set to None).')
            self.connected = False
            self.joint_handles = {}

    def check_and_reconnect(self):
        if not self.connected or self.client is None or self.sim is None:
            logger.warning("CoppeliaSim ZMQ connection lost or inactive. Attempting to reconnect...")
            self.disconnect()
            time.sleep(1)
            return self.connect()
        
        try:
            self.sim.getSimulationState()
            return True
        except Exception as e:
            logger.warning(f"ZMQ API call failed ({e}). Reconnecting...")
            self.disconnect()
            time.sleep(1)
            return self.connect()

    def _set_joint_position(self, joint_name: str, angle_degrees: float):
        if not self.check_and_reconnect():
            return "Error: Not connected to CoppeliaSim simulation."

        if joint_name not in self.joint_handles:
            return f"Error: Logical Joint '{joint_name}' handle not found. This should not happen if all handles were acquired in connect()."

        angle_radians = angle_degrees * (3.1415926535 / 180.0)
        self.sim.setJointTargetPosition(self.joint_handles[joint_name], angle_radians)

        logger.info(f"CoppeliaSim (ZMQ): Set {joint_name} to {angle_degrees}°.")
        return f"Successfully set {joint_name} to {angle_degrees} degrees."
    
    # --- LLM Callable Tools (Exposed to the Agent) ---
    # Simplified tools for joint control only

    def set_robot_joint_angle(self, joint_name: str, angle_degrees: float) -> str:
        """Sets a specific joint of the KUKA LBR iiwa robotic arm to a target angle in degrees.
        Valid joint names are: KUKA_joint1, KUKA_joint2, KUKA_joint3, KUKA_joint4, KUKA_joint5, KUKA_joint6, KUKA_joint7.
        Example: set_robot_joint_angle(joint_name='KUKA_joint1', angle_degrees=45.0)"""
        valid_joints = ['KUKA_joint1', 'KUKA_joint2', 'KUKA_joint3', 'KUKA_joint4', 'KUKA_joint5', 'KUKA_joint6', 'KUKA_joint7']
        if joint_name not in valid_joints:
            return f"Error: Invalid joint name '{joint_name}'. Valid joints are: {', '.join(valid_joints)}."

        return self._set_joint_position(joint_name, angle_degrees)

    def reset_arm_position(self) -> str:
        """Resets all joints of the KUKA LBR iiwa robotic arm to a predefined home or default position (0 degrees for all joints)."""
        if not self.check_and_reconnect():
            return "Error: Not connected to CoppeliaSim simulation."
        
        home_angles = {
            'KUKA_joint1': 0.0,
            'KUKA_joint2': 0.0,
            'KUKA_joint3': 0.0,
            'KUKA_joint4': 0.0,
            'KUKA_joint5': 0.0,
            'KUKA_joint6': 0.0,
            'KUKA_joint7': 0.0,
        }
        
        results = []
        for joint, angle in home_angles.items():
            res_msg = self._set_joint_position(joint, angle)
            results.append(res_msg)
            time.sleep(0.05)
        
        return "Arm reset to home position: " + "; ".join(results)

    def get_joint_angle(self, joint_name: str) -> str:
        """Retrieves the current angle of a specific joint in degrees.
        Valid joint names are: KUKA_joint1, KUKA_joint2, KUKA_joint3, KUKA_joint4, KUKA_joint5, KUKA_joint6, KUKA_joint7."""
        if not self.check_and_reconnect():
            return "Error: Not connected to CoppeliaSim simulation."

        if joint_name not in self.joint_handles:
            return f"Error: Joint '{joint_name}' handle not found."

        angle_radians = self.sim.getJointPosition(self.joint_handles[joint_name])
        
        angle_degrees = angle_radians * (180.0 / 3.1415926535)
        logger.info(f"CoppeliaSim (ZMQ): {joint_name} current angle is {angle_degrees:.2f}°.")
        return f"The current angle of {joint_name} is {angle_degrees:.2f} degrees."

sim_robot = CoppeliaSimRobot()