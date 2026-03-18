# SPDX-License-Identifier: LGPL-3.0-only

"""Validation of an item's YAML representation."""


class YamlValidator:
    """Validates the schema of the Item's YAML file."""

    @staticmethod
    @staticmethod
    def validate_item_yaml(item_dict):
        """Validate a dictionary of item's attributes read from YAML."""
        if not isinstance(item_dict, dict):
            raise ValueError("Item must be a dictionary")
    
        # Check for required fields
        if 'name' not in item_dict:
            raise ValueError("Item must have a 'name' field")
    
        # Validate name is a string
        if not isinstance(item_dict['name'], str):
            raise ValueError("Item 'name' must be a string")
    
        # Validate optional fields if present
        if 'description' in item_dict and not isinstance(item_dict['description'], str):
            raise ValueError("Item 'description' must be a string")
    
        if 'type' in item_dict and not isinstance(item_dict['type'], str):
            raise ValueError("Item 'type' must be a string")
    
        if 'attributes' in item_dict and not isinstance(item_dict['attributes'], dict):
            raise ValueError("Item 'attributes' must be a dictionary")
    
        return True
