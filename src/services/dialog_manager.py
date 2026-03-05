"""
对话管理服务
管理对话状态、上下文、意图识别
"""
import json
import logging
from typing import Any, Dict, List, Optional
from uuid import UUID

from src.core.config import settings
from src.models.schemas import Question, LogicRule

logger = logging.getLogger(__name__)


class DialogState:
    """对话状态"""
    INIT = "init"
    OPENING = "opening"
    QUESTIONING = "questioning"
    CLOSING = "closing"
    COMPLETED = "completed"
    TRANSFERRED = "transferred"


class DialogContext:
    """对话上下文"""
    
    def __init__(
        self,
        call_id: UUID,
        customer_name: str,
        template_content: str,
        questions: List[Question],
        logic_rules: List[LogicRule],
        variables: Dict[str, Any]
    ):
        self.call_id = call_id
        self.customer_name = customer_name
        self.template_content = template_content
        self.questions = questions
        self.logic_rules = logic_rules
        self.variables = variables
        
        self.state = DialogState.INIT
        self.current_question_idx = 0
        self.answers: Dict[str, Any] = {}
        self.history: List[Dict[str, str]] = []
        self.interrupt_count = 0
        
    def get_current_question(self) -> Optional[Question]:
        """获取当前问题"""
        if self.current_question_idx < len(self.questions):
            return self.questions[self.current_question_idx]
        return None
    
    def record_answer(self, question_id: str, answer: Any):
        """记录答案"""
        self.answers[question_id] = answer
        
    def next_question(self):
        """进入下一个问题"""
        self.current_question_idx += 1
        
    def add_to_history(self, speaker: str, content: str):
        """添加到对话历史"""
        self.history.append({
            "speaker": speaker,
            "content": content,
            "timestamp": None  # 由调用方填充
        })
        
    def get_history_text(self, max_turns: int = 10) -> str:
        """获取格式化的对话历史"""
        recent_history = self.history[-max_turns:]
        lines = []
        for item in recent_history:
            speaker = "AI" if item["speaker"] == "ai" else "客户"
            lines.append(f"{speaker}: {item['content']}")
        return "\n".join(lines)
    
    def should_transfer_to_human(self) -> bool:
        """是否应该转人工"""
        # 转人工条件：
        # 1. 客户明确要求人工
        # 2. 多次打断（超过3次）
        # 3. 对话陷入循环
        if self.interrupt_count > 3:
            return True
        return False


class DialogManager:
    """对话管理器"""
    
    def __init__(self, voice_engine):
        self.voice_engine = voice_engine
        self.active_dialogs: Dict[UUID, DialogContext] = {}
        
    def create_dialog(
        self,
        call_id: UUID,
        customer_name: str,
        template_content: str,
        questions: List[Question],
        logic_rules: List[LogicRule],
        variables: Dict[str, Any]
    ) -> DialogContext:
        """创建新对话"""
        context = DialogContext(
            call_id=call_id,
            customer_name=customer_name,
            template_content=template_content,
            questions=questions,
            logic_rules=logic_rules,
            variables=variables
        )
        self.active_dialogs[call_id] = context
        return context
    
    def get_dialog(self, call_id: UUID) -> Optional[DialogContext]:
        """获取对话上下文"""
        return self.active_dialogs.get(call_id)
    
    def end_dialog(self, call_id: UUID):
        """结束对话"""
        if call_id in self.active_dialogs:
            del self.active_dialogs[call_id]
    
    async def generate_opening(self, context: DialogContext) -> str:
        """生成开场白"""
        context.state = DialogState.OPENING
        
        # 替换模板变量
        opening = context.template_content.format(**context.variables)
        
        # 添加身份说明
        full_opening = f"您好，{context.customer_name}。我是智能客服助手，{opening}请问您现在方便接听电话吗？"
        
        context.add_to_history("ai", full_opening)
        return full_opening
    
    async def handle_customer_response(
        self,
        context: DialogContext,
        customer_text: str
    ) -> str:
        """
        处理客户回复
        
        Args:
            context: 对话上下文
            customer_text: 客户说的话
            
        Returns:
            AI回复
        """
        context.add_to_history("customer", customer_text)
        
        # 检查是否需要转人工
        if context.should_transfer_to_human():
            context.state = DialogState.TRANSFERRED
            return "好的，我为您转接人工客服，请稍等。"
        
        # 根据当前状态处理
        if context.state == DialogState.OPENING:
            return await self._handle_opening_response(context, customer_text)
        elif context.state == DialogState.QUESTIONING:
            return await self._handle_question_response(context, customer_text)
        else:
            return await self._generate_fallback_response(context, customer_text)
    
    async def _handle_opening_response(
        self,
        context: DialogContext,
        customer_text: str
    ) -> str:
        """处理开场阶段的回复"""
        # 检查客户是否方便
        text_lower = customer_text.lower()
        
        if any(word in text_lower for word in ["方便", "可以", "说吧", "请讲"]):
            # 客户方便，进入问答阶段
            context.state = DialogState.QUESTIONING
            question = context.get_current_question()
            if question:
                response = f"感谢您的配合。{question.text}"
                context.add_to_history("ai", response)
                return response
            else:
                return await self._generate_closing(context)
        elif any(word in text_lower for word in ["不方便", "现在不行", "忙", "没时间"]):
            # 客户不方便，询问合适时间
            response = "理解理解，那请问您什么时候方便呢？我可以稍后联系您。"
            context.add_to_history("ai", response)
            return response
        else:
            # 模糊回答，使用LLM判断
            return await self._generate_llm_response(context, customer_text)
    
    async def _handle_question_response(
        self,
        context: DialogContext,
        customer_text: str
    ) -> str:
        """处理问答阶段的回复"""
        current_question = context.get_current_question()
        
        if not current_question:
            # 所有问题已问完
            return await self._generate_closing(context)
        
        # 提取答案
        answer = await self._extract_answer(customer_text, current_question)
        context.record_answer(current_question.id, answer)
        
        # 检查跳转逻辑
        next_question_id = await self._check_logic_rules(
            context, current_question.id, answer
        )
        
        if next_question_id:
            # 跳转到指定问题
            for idx, q in enumerate(context.questions):
                if q.id == next_question_id:
                    context.current_question_idx = idx
                    break
        else:
            context.next_question()
        
        # 获取下一个问题
        next_question = context.get_current_question()
        if next_question:
            response = next_question.text
            context.add_to_history("ai", response)
            return response
        else:
            return await self._generate_closing(context)
    
    async def _extract_answer(
        self,
        text: str,
        question: Question
    ) -> Any:
        """从文本中提取答案"""
        if question.type == "single":
            # 单选题，匹配选项
            for option in (question.options or []):
                if option in text:
                    return option
            return text
        elif question.type == "multiple":
            # 多选题
            selected = []
            for option in (question.options or []):
                if option in text:
                    selected.append(option)
            return selected if selected else text
        else:
            # 开放性问题
            return text
    
    async def _check_logic_rules(
        self,
        context: DialogContext,
        question_id: str,
        answer: Any
    ) -> Optional[str]:
        """检查逻辑跳转规则"""
        for rule in context.logic_rules:
            if rule.question_id == question_id:
                # 简单条件判断（可根据需要扩展）
                if str(answer) in rule.condition:
                    return rule.target_question_id
        return None
    
    async def _generate_closing(self, context: DialogContext) -> str:
        """生成结束语"""
        context.state = DialogState.CLOSING
        
        closing = "感谢您的配合，您的反馈对我们非常重要。祝您生活愉快，再见！"
        context.add_to_history("ai", closing)
        
        context.state = DialogState.COMPLETED
        return closing
    
    async def _generate_llm_response(
        self,
        context: DialogContext,
        customer_text: str
    ) -> str:
        """使用LLM生成回复"""
        system_prompt = """你是一个智能客服助手，正在进行电话回访。
请根据对话历史，自然、礼貌地回复客户。
如果客户回答模糊，请礼貌地请客户明确回答。
保持对话简洁，不要长篇大论。"""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"对话历史：\n{context.get_history_text()}\n\n客户说：{customer_text}\n\n请回复："}
        ]
        
        response = await self.voice_engine.generate_response(messages)
        context.add_to_history("ai", response)
        return response
    
    async def _generate_fallback_response(
        self,
        context: DialogContext,
        customer_text: str
    ) -> str:
        """生成兜底回复"""
        response = "抱歉，我没太听懂您的意思。能请您再说一遍吗？"
        context.add_to_history("ai", response)
        return response
