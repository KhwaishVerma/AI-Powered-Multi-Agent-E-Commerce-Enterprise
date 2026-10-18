import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import accuracy_score, confusion_matrix

LABELS = ["Fast", "Medium", "Slow"]
EXCLUDED = ["Delivery_Time", "Delivery_Category", "Order_ID", "Customer_ID"]

def train_delivery_tree(df):
    work=df.copy()
    work["Delivery_Category"]=pd.cut(work["Delivery_Time"],bins=[0,3,5,8],labels=LABELS,include_lowest=True)
    y=work["Delivery_Category"].astype(str)
    X=pd.get_dummies(work.drop(columns=[c for c in EXCLUDED if c in work.columns]),drop_first=True)
    X=X.replace([np.inf,-np.inf],np.nan).fillna(X.median(numeric_only=True)).fillna(0)
    Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.2,random_state=42,stratify=y)
    model=DecisionTreeClassifier(max_depth=4,random_state=42).fit(Xtr,ytr)
    pred=model.predict(Xte)
    imp=pd.Series(model.feature_importances_,index=X.columns).sort_values(ascending=False)
    return {"model":model,"features":list(X.columns),"accuracy":float(accuracy_score(yte,pred)),
            "confusion_matrix":confusion_matrix(yte,pred,labels=LABELS).tolist(),
            "feature_importance":[{"feature":str(k),"importance":float(v),"percentage":float(v*100)}
                                  for k,v in imp[imp>0].head(15).items()]}
