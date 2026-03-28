# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTIBILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
# General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <http://www.gnu.org/licenses/>.

import bpy
bl_info = {
    "name": "h4ra_shape_key",
    "author": "h4ra",
    "description": "",
    "blender": (4, 5, 0),
    "version": (0, 0, 1),
    "location": "",
    "warning": "",
    "category": "COMMUNITY",
}

from . import operators 
import importlib

if "operators" in locals():
    importlib.reload(operators)

def menu_register_func(cls,context):
    cls.layout.separator()
    cls.layout.operator("h4ra.shape_key_add_under_active", icon = 'ADD')
    cls.layout.operator("h4ra.shape_key_add_mix_under_active", icon = 'ADD')

classes = [operators.H4RA_SK_OT_AddShapeKeyUnderActiveShapeOperator,
           operators.H4RA_SK_OT_NewShapefromMixUnderActiveShapeOperator,
           operators.H4RA_SK_OT_ShapeKeySeparateOperator,
           operators.H4RA_SK_PG_Settings,
           operators.H4RA_SK_PT_Panel
           ]

def register():
    for c in classes:
        bpy.utils.register_class(c)
    bpy.types.MESH_MT_shape_key_context_menu.prepend(menu_register_func)
    bpy.types.Scene.h4ra_sk_settings = bpy.props.PointerProperty(type=operators.H4RA_SK_PG_Settings)
    print(f"アドオン{bl_info['name']}は有効化されました")


def unregister():
    bpy.types.MESH_MT_shape_key_context_menu.remove(menu_register_func)
    del bpy.types.Scene.h4ra_sk_settings
    for c in reversed(classes):
        bpy.utils.unregister_class(c)
    print(f"アドオン{bl_info['name']}は無効化されました")