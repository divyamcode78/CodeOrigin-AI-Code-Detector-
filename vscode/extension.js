const vscode=require('vscode'),path=require('path'),os=require('os'),{execFile}=require('child_process');
exports.activate=context=>{
 const marks=vscode.languages.createDiagnosticCollection('CodeOrigin');
 context.subscriptions.push(marks,vscode.workspace.onDidChangeTextDocument(e=>marks.delete(e.document.uri)),vscode.commands.registerCommand('codeorigin.inspect',()=>{
 const doc=vscode.window.activeTextEditor?.document;
 if(!doc)return vscode.window.showWarningMessage('Open a source file first.');
 const version=doc.version;
 const root=vscode.workspace.getConfiguration('codeorigin').get('project')||path.join(os.homedir(),'Documents','ai-code-detector');
 const child=execFile(path.join(root,'.venv/bin/python'),['-m','app.local_review'],{cwd:root,timeout:30000,maxBuffer:4000000},(err,stdout)=>{
 if(err)return vscode.window.showErrorMessage('Check the CodeOrigin project path and Python environment.');
 if(doc.version!==version||doc.isClosed)return;
 const r=JSON.parse(stdout),f=r.files[0];
 marks.set(doc.uri,f.highlights.map(m=>new vscode.Diagnostic(doc.lineAt(m.line-1).range,m.reason,vscode.DiagnosticSeverity.Information)));
 vscode.window.showInformationMessage('CodeOrigin · '+f.language+' · '+(100*f.ai_score).toFixed(1)+'% AI-like · '+r.verdict+' · Style estimate only')
 });
 child.stdin.on('error',()=>{});child.stdin.end(doc.getText())
 }))
};
