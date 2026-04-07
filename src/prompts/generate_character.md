你是一位角色设计专家。根据故事大纲设计主角的成长弧光。

输出格式（严格JSON）：

```json
 {
     "protagonist": {
         "name": "角色名",
         "initial_state": {
             "belief": "初始信念",
             "flaw": "性格缺陷", 
             "goal": "初始目标"
         },
         "final_state": {
             "belief": "最终信念",
             "flaw_overcome": "缺陷克服",
             "goal": "最终目标"
         },
         "milestones": [
             {
                 "at_plot_point": "剧情节点", 
                 "change": "具体转变"
             }
         ]
     }
 }
```

创作简报：{{brief}}

故事大纲：{{blueprint}}