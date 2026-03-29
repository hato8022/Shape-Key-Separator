import bpy
import itertools
import time


class BASE_h4ra_ShapeKeyOperator:

    def check_target_type(self, obj, target_type):
        if obj is None:
            self.report({"WARNING"}, "対象のオブジェクトが存在していません")
            return False
        if obj.type != target_type:
            self.report({"WARNING"}, "ターゲットタイプが一致しません")
            return False
        return True

    def is_shapekey_in_obj(self, obj):
        if self.check_target_type(obj, "MESH") != True:
            return False
        return obj.data.shape_keys is not None

    # operator
    def shape_key_add_under_active_shape(self, suffix="_mix", from_mix=False, offset=0):
        active_obj = bpy.context.active_object

        if self.is_shapekey_in_obj(active_obj) != True:
            return {"CANCELLED"}

        active_obj_shape_key_num = len(active_obj.data.shape_keys.key_blocks)

        target_shapekey_index = active_obj.active_shape_key_index
        target_shapekey = active_obj.data.shape_keys.key_blocks[target_shapekey_index]

        active_obj.shape_key_add(from_mix=from_mix)

        active_obj.active_shape_key_index = active_obj_shape_key_num

        new_shapekey_index = active_obj.active_shape_key_index
        new_shapekey = active_obj.data.shape_keys.key_blocks[new_shapekey_index]

        new_shapekey.name = f"{target_shapekey.name}{suffix}"

        index_dist = (new_shapekey_index - target_shapekey_index - 1) - offset
        if index_dist > 0:
            for o in range(index_dist):
                bpy.ops.object.shape_key_move(type="UP")

        print("オペレータを実行しました")

        return {"FINISHED"}

    def execute(self, context):
        raise NotImplementedError()


class H4RA_SK_OT_AddShapeKeyUnderActiveShapeOperator(
    bpy.types.Operator, BASE_h4ra_ShapeKeyOperator
):
    bl_idname = "h4ra.shape_key_add_under_active"
    bl_label = "Add Shape Key under Active Shape"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        return self.shape_key_add_under_active_shape()


class H4RA_SK_OT_NewShapefromMixUnderActiveShapeOperator(
    bpy.types.Operator, BASE_h4ra_ShapeKeyOperator
):
    bl_idname = "h4ra.shape_key_add_mix_under_active"
    bl_label = "New Shape from Mix under Active Shape"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        return self.shape_key_add_under_active_shape(from_mix=True)


# UI表示用の設定プロパティ用クラス
# 注意が出ていますがBlenderAPIの仕様なので問題ありません
class H4RA_SK_PG_Settings(bpy.types.PropertyGroup):
    under_active: bpy.props.BoolProperty(name="アクティブの下に追加", default=True)
    only_active_shape: bpy.props.BoolProperty(name="アクティブのみ分割", default=True)
    reverse_suffix: bpy.props.BoolProperty(name="接尾語を反転", default=False)
    sep_axis: bpy.props.BoolVectorProperty(
        name="分割軸(X,Y,Z)", default=(True, False, False)
    )
    center_object: bpy.props.PointerProperty(type=bpy.types.Object, name="")


class Base_ShapeKeySeparate(BASE_h4ra_ShapeKeyOperator):

    prefix = "h4ra_SKS_prefix"
    margin = 0.001

    @property
    def ui_panel(self):
        return bpy.context.scene.h4ra_sk_settings

    def get_axis_config(self):
        if self.get_reverse_suffix_flag():
            axis_config = {
                0: ("Right", "Left"),
                1: ("Back", "Front"),
                2: ("Up", "Down"),
            }
        else:
            axis_config = {
                0: ("Left", "Right"),
                1: ("Front", "Back"),
                2: ("Up", "Down"),
            }
        return axis_config

    def get_only_active_shape_flag(self):
        return self.ui_panel.only_active_shape

    def get_under_active_flag(self):
        return self.ui_panel.under_active

    def get_reverse_suffix_flag(self):
        return self.ui_panel.reverse_suffix

    def get_sep_axis(self):
        return self.ui_panel.sep_axis

    def get_resolved_center(self, obj):
        center_obj = self.ui_panel.center_object
        if center_obj:
            return obj.matrix_world.inverted() @ center_obj.matrix_world.translation
        return (0.0, 0.0, 0.0)

    # region 対称軸から、必要な頂点グループ名群を取得  get_target_vg_names(sep_axis):
    # 現在選択されている対称軸から、必要な頂点グループ名群を取得
    def get_target_vg_names(self, sep_axis):
        selected_pairs = []
        for i in range(3):
            if sep_axis[i] == True:
                selected_pairs.append(self.get_axis_config()[i])
        if not selected_pairs:
            return []
        combinations = list(itertools.product(*selected_pairs))
        return ["_".join(combo) for combo in combinations]

    # endregion

    # region 頂点グループリストから過不足を確認する attach_vg_2_object(obj,vg_names)
    def check_vg_object(self, obj, vg_names):
        dif_vg_list = []
        for vg_name in vg_names:
            vg_name = self.add_prefix_2_name(vg_name, self.prefix)
            if vg_name not in obj.vertex_groups:
                dif_vg_list.append(vg_name)
        return dif_vg_list

    # 頂点グループ名リストにない頂点グループを作る
    def attach_vg_2_object(self, obj, vg_names):
        is_vg_list = self.check_vg_object(obj, vg_names)
        for vg_name in is_vg_list:
            obj.vertex_groups.new(name=vg_name)
        return is_vg_list

    # endregion

    # region オブジェクトから頂点グループを削除 remove_all_vg_from_object(obj,vg_names)
    def remove_vg_from_object(self, obj, vg_name):
        vg = obj.vertex_groups.get(vg_name)
        if vg is not None:
            obj.vertex_groups.remove(vg)

    # オブジェクトからリストすべての頂点グループを削除
    def remove_all_vg_from_object(self, obj, vg_names):
        for vg_name in vg_names:
            vg = obj.vertex_groups.get(vg_name)
            if vg is not None:
                obj.vertex_groups.remove(vg)

    def remove_vg_from_object_by_prefix(self, obj, prefix):
        vgs = obj.vertex_groups
        remove_vg_names = [vg.name for vg in vgs if vg.name.startswith(prefix)]
        self.remove_all_vg_from_object(obj, remove_vg_names)

    # endregion

    def add_prefix_2_name(self, name, prefix="prefix"):
        return f"{prefix}_{name}"

    def add_prefix_2_names(self, names, prefix="prefix"):
        return [self.add_prefix_2_name(name, prefix) for name in names]

    def remove_prefix_from_name(self, name, prefix="prefix"):
        prefix_len = len(prefix) + 1
        return name[prefix_len:]

    def remove_prefix_from_names(self, names, prefix="prefix"):
        return [self.remove_prefix_from_name(name, prefix) for name in names]

    # 頂点に頂点グループを設定する
    # これをはじめに呼び出す
    def attach_vg_2_v(self, obj, vg_names):
        if not vg_names:
            return

        self.attach_vg_2_object(obj, vg_names)

        sep_axis = self.get_sep_axis()
        center_pos = self.get_resolved_center(obj)
        margin = self.margin

        weight_1_0 = {name: [] for name in vg_names}
        weight_0_5 = {name: [] for name in vg_names}

        for v in obj.data.vertices:
            valid_states = []
            is_margin = False

            for i in range(3):
                if sep_axis[i]:
                    states = []
                    dist = v.co[i] - center_pos[i]

                    if abs(dist) <= margin:
                        states.extend(self.get_axis_config()[i])
                        is_margin = True
                    else:
                        if i == 0:
                            states.append(
                                self.get_axis_config()[0][0]
                                if dist < 0
                                else self.get_axis_config()[0][1]
                            )
                        elif i == 1:
                            states.append(
                                self.get_axis_config()[1][0]
                                if dist < 0
                                else self.get_axis_config()[1][1]
                            )
                        elif i == 2:
                            states.append(
                                self.get_axis_config()[2][0]
                                if dist > 0
                                else self.get_axis_config()[2][1]
                            )

                    valid_states.append(states)

            v_combos = list(itertools.product(*valid_states))

            for combo in v_combos:
                vg_name = "_".join(combo)
                if vg_name in vg_names:
                    if is_margin:
                        weight_0_5[vg_name].append(v.index)
                    else:
                        weight_1_0[vg_name].append(v.index)

        # 最後に一括でウェイトを流し込む
        for vg_name in vg_names:
            prefixed_name = self.add_prefix_2_name(vg_name, self.prefix)
            vg = obj.vertex_groups.get(prefixed_name)
            if vg is not None:
                if weight_1_0[vg_name]:
                    vg.add(weight_1_0[vg_name], 1.0, "REPLACE")
                if weight_0_5[vg_name]:
                    vg.add(weight_0_5[vg_name], 0.5, "REPLACE")

    def add_separate_shape(self, obj, vg_names):
        if not obj.data.shape_keys:
            return

        sk_blocks = obj.data.shape_keys.key_blocks
        active_sk = obj.active_shape_key

        original_index = obj.active_shape_key_index

        if original_index == 0:
            return

        # flag
        only_active_flag = self.get_only_active_shape_flag()
        under_flag = self.get_under_active_flag()

        backup_value = self.save_storage_sks_value(sk_blocks)
        backup_vg = self.save_storage_sks_vg(sk_blocks)

        if only_active_flag:
            for sk in sk_blocks:
                sk.value = 0.0
            active_sk.value = 1.0

        for i, vg_name in enumerate(vg_names):
            obj.active_shape_key_index = original_index
            vg_name = self.add_prefix_2_name(vg_name, self.prefix)
            if only_active_flag:
                active_sk.vertex_group = vg_name
            else:
                for sk in sk_blocks:
                    sk.vertex_group = vg_name

            # 焼き込み
            vg_name = self.remove_prefix_from_name(vg_name, self.prefix)
            if under_flag:
                self.shape_key_add_under_active_shape(
                    suffix=f"_{vg_name}", from_mix=True, offset=i
                )
                obj.active_shape_key.vertex_group = ""
            else:
                new_sk = obj.shape_key_add(from_mix=True)
                new_sk.name = f"{active_sk.name}_{vg_name}"
                new_sk.vertex_group = ""

        self.load_storage_sks_value(sk_blocks, backup_value)
        self.load_storage_sks_vg(sk_blocks, backup_vg)

    # save and load sk status
    def save_storage_sks_value(self, sk_blocks):
        return {sk.name: sk.value for sk in sk_blocks}

    def save_storage_sks_vg(self, sk_blocks):
        return {sk.name: sk.vertex_group for sk in sk_blocks}

    def load_storage_sks_value(self, sk_blocks, sk_value_dict):
        for sk in sk_blocks:
            if sk.name in sk_value_dict:
                sk.value = sk_value_dict.get(sk.name)

    def load_storage_sks_vg(self, sk_blocks, sk_vg_dict):
        for sk in sk_blocks:
            if sk.name in sk_vg_dict:
                sk.vertex_group = sk_vg_dict.get(sk.name, "")

    def separate_shape_key(self, obj):

        if self.is_shapekey_in_obj(obj) != True:
            return {"CANCELLED"}

        sep_axis = self.get_sep_axis()
        vg_names = self.get_target_vg_names(sep_axis)

        try:
            self.attach_vg_2_v(obj, vg_names)

            self.add_separate_shape(obj, vg_names)

            if vg_names:
                self.remove_vg_from_object_by_prefix(obj, self.prefix)

            self.report({"INFO"}, "シェイプキーの分割が成功しました")
            return {"FINISHED"}

        except Exception as e:
            self.report({"ERROR"}, f"エラーが発生しました: {e}")
            return {"CANCELLED"}


# サイドバー（Nメニュー）のパネル
class H4RA_SK_PT_Panel(bpy.types.Panel):
    bl_label = "Shape Key Separator"
    bl_idname = "H4RA_SK_PT_Panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "SKS"

    def draw(self, context):
        layout = self.layout
        settings = context.scene.h4ra_sk_settings  # プロパティを取得

        # メニューに設定項目
        layout.prop(settings, "under_active")
        layout.prop(settings, "only_active_shape")
        layout.prop(settings, "reverse_suffix")

        layout.label(text="分割する軸を選択")
        row = layout.row()
        row.prop(settings, "sep_axis", index=0, text="X")
        row.prop(settings, "sep_axis", index=1, text="Y")
        row.prop(settings, "sep_axis", index=2, text="Z")

        layout.separator()
        layout.label(text="中心オブジェクト")
        layout.prop(settings, "center_object")

        layout.separator()
        # 実行ボタン
        layout.operator(
            "object.h4ra_sk_ot_shapekeyseparate",
            text="シェイプキーを分割",
            icon="MOD_MIRROR",
        )


class H4RA_SK_OT_ShapeKeySeparateOperator(bpy.types.Operator, Base_ShapeKeySeparate):
    bl_idname = "object.h4ra_sk_ot_shapekeyseparate"
    bl_label = "H4RA_SK_OT_ShapeKeySeparate"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        obj = bpy.context.active_object
        start_time = time.perf_counter()
        result = self.separate_shape_key(obj)

        end_time = time.perf_counter()
        elapsed_time = end_time - start_time
        print(f"SKS実行完了: {elapsed_time:.4f} 秒")

        return result
