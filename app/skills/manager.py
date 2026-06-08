"""
Skill 管理器 —— 动态加载、热更新、管理技能模块
技能是一个 Python 文件，包含 name/description/system_prompt 变量
"""
import os
import sys
import importlib.util
from typing import Optional
from app.config import SKILL_DIR


class Skill:
    """单个技能"""
    def __init__(self, name: str, description: str, system_prompt: str, file_path: str):
        self.name = name
        self.description = description
        self.system_prompt = system_prompt
        self.file_path = file_path
        self.enabled = True

    def __repr__(self):
        return f"Skill({self.name})"


class SkillManager:
    """技能管理器：加载、列表、启用/禁用、热更新"""

    def __init__(self, skill_dir: str = SKILL_DIR):
        self.skill_dir = skill_dir
        self.skills: dict[str, Skill] = {}
        self.load_all()

    def load_all(self):
        """加载所有技能文件"""
        self.skills.clear()
        if not os.path.isdir(self.skill_dir):
            os.makedirs(self.skill_dir, exist_ok=True)
            return
        for fname in sorted(os.listdir(self.skill_dir)):
            if fname.endswith(".py") and not fname.startswith("_"):
                skill = self._load_skill_file(fname)
                if skill:
                    self.skills[skill.name] = skill

    def _load_skill_file(self, fname: str) -> Optional[Skill]:
        """从 .py 文件加载一个技能"""
        file_path = os.path.join(self.skill_dir, fname)
        try:
            spec = importlib.util.spec_from_file_location(fname[:-3], file_path)
            if spec is None or spec.loader is None:
                return None
            module = importlib.util.module_from_spec(spec)
            sys.modules[fname[:-3]] = module
            spec.loader.exec_module(module)

            name = getattr(module, "name", fname[:-3])
            description = getattr(module, "description", "无描述")
            system_prompt = getattr(module, "system_prompt", "")
            return Skill(name, description, system_prompt, file_path)
        except Exception as e:
            print(f"[SkillManager] 加载 {fname} 失败: {e}")
            return None

    def reload(self):
        """热更新：清除缓存后重新加载"""
        # 清除已导入的 skill 模块
        for key in list(sys.modules.keys()):
            if key.startswith("app.skills.builtin.") or any(
                key.endswith(fname[:-3]) for fname in os.listdir(self.skill_dir)
            ):
                del sys.modules[key]
        self.load_all()

    def list_skills(self) -> list[dict]:
        """列出所有已加载的技能"""
        return [
            {"name": s.name, "description": s.description, "enabled": s.enabled}
            for s in self.skills.values()
        ]

    def get_system_prompt(self, skill_names: list[str]) -> str:
        """获取指定技能组合的 system prompt"""
        prompts = []
        for name in skill_names:
            skill = self.skills.get(name)
            if skill and skill.enabled:
                prompts.append(f"## {skill.name}\n{skill.system_prompt}")
        return "\n\n".join(prompts) if prompts else ""

    def get_active_names(self) -> list[str]:
        """获取已启用的技能名称列表"""
        return [s.name for s in self.skills.values() if s.enabled]

    def toggle(self, name: str) -> bool:
        """切换技能启用状态"""
        skill = self.skills.get(name)
        if skill:
            skill.enabled = not skill.enabled
            return skill.enabled
        return False


# 全局单例
skill_manager = SkillManager()
