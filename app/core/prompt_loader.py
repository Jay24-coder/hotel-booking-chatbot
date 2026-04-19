"""
Utility for loading prompt YAML files from the local ``agents/prompts`` directory.

Supports simple keys (e.g., ``"router"``) as well as dotted keys
(``"agents.support.gift"``). Keys are mapped to ``.yaml`` files within the
``agents/prompts`` directory. Returns the text content of the prompt or ``None`` if the
file does not exist.
"""

from pathlib import Path
from typing import Optional
import yaml

from loguru import logger

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "agents" / "prompts"


def load_prompt(key: str) -> Optional[str]:
    """
    Load a prompt by key from the prompts directory.

    Args:
        key: Identifier for the prompt. May include dots (e.g., "agents.support.gift")
             or be a simple name like "router". Supports both YAML and markdown files.

    Returns:
        The prompt text if found, otherwise ``None``.
    """
    key = (key or "").strip().strip("/ ")
    if not key:
        logger.warning("Empty prompt key provided.")
        return None

    candidate_paths = _build_candidate_paths(key)

    for candidate in candidate_paths:
        prompt_path = PROMPTS_DIR / candidate
        
        if not prompt_path.exists():
            continue
        
        # Handle YAML files
        if prompt_path.suffix in (".yaml", ".yml"):
            try:
                content = prompt_path.read_text(encoding="utf-8")
                # Parse YAML and extract prompt content
                parsed = yaml.safe_load(content)
                
                # Handle dictionary with "prompt" key (most common structure)
                if isinstance(parsed, dict):
                    if "prompt" in parsed:
                        prompt_value = parsed["prompt"]
                        # Handle None values gracefully
                        if prompt_value is None:
                            logger.warning("Prompt key found but value is None in %s", prompt_path)
                            return None
                        # Strip leading/trailing whitespace from multiline YAML strings
                        if isinstance(prompt_value, str):
                            return prompt_value.strip()
                        # Return non-string values as-is (for flexibility)
                        return prompt_value
                    # If dict but no "prompt" key, log and try to return first value
                    elif len(parsed) == 1:
                        first_value = next(iter(parsed.values()))
                        logger.debug("YAML dict has no 'prompt' key in %s, using first value", prompt_path)
                        return first_value.strip() if isinstance(first_value, str) else first_value
                    else:
                        logger.warning("YAML dict in %s has no 'prompt' key and multiple keys", prompt_path)
                        return None
                
                # If it's just a string, return it directly
                elif isinstance(parsed, str):
                    return parsed.strip()
                
                # If it's None or empty, return None
                elif parsed is None:
                    logger.warning("YAML file %s parsed to None", prompt_path)
                    return None
                
                # Fallback: return raw content if structure is unexpected
                else:
                    logger.warning("Unexpected YAML structure in %s, returning raw content", prompt_path)
                    return content
                    
            except yaml.YAMLError as e:
                logger.error("Failed to parse YAML file %s: %s. Returning raw content.", prompt_path, e)
                return prompt_path.read_text(encoding="utf-8")
            except Exception as e:
                logger.error("Unexpected error reading YAML file %s: %s", prompt_path, e)
                return None
        
        # Handle markdown files (for backward compatibility)
        elif prompt_path.suffix == ".md":
            return prompt_path.read_text(encoding="utf-8")

    logger.error("Prompt '%s' not found in %s", key, PROMPTS_DIR)
    return None


def _build_candidate_paths(key: str) -> list[str]:
    """
    Build possible relative file paths for a prompt key.
    Supports both YAML and markdown file extensions.
    """
    candidates: list[str] = []

    def _append(path: str):
        cleaned = path.strip("/")
        if cleaned and cleaned not in candidates:
            candidates.append(cleaned)

    # Map old keys to new keys
    key_mapping = {
        "supervisor": "supervisor",
        "faq": "faq",
        "booking": "booking",
    }
    
    # Use mapped key if available, otherwise use original
    mapped_key = key_mapping.get(key, key)

    # Original key (with and without extensions)
    _append(mapped_key)
    if not mapped_key.endswith((".yaml", ".yml", ".md")):
        _append(f"{mapped_key}.yaml")
        _append(f"{mapped_key}.md")

    # Dot notation mapped to directories
    if "." in mapped_key:
        dot_path = mapped_key.replace(".", "/")
        _append(dot_path)
        if not dot_path.endswith((".yaml", ".yml", ".md")):
            _append(f"{dot_path}.yaml")
            _append(f"{dot_path}.md")

        # Also allow referencing just the final segment (common naming)
        last_segment = mapped_key.split(".")[-1]
    else:
        last_segment = mapped_key

    if last_segment:
        _append(last_segment)
        if not last_segment.endswith((".yaml", ".yml", ".md")):
            _append(f"{last_segment}.yaml")
            _append(f"{last_segment}.md")

    return candidates

