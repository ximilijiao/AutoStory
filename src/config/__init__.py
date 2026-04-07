import os
from src.config.loader import load_yaml_config
from src.utils.utils import get_project_base_directory

from dotenv import load_dotenv


# Load environment variables
load_dotenv()

# init config
CONF = config = load_yaml_config(os.path.join(
    get_project_base_directory(), "conf.yaml"))

