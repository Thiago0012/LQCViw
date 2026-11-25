"""Experimental Qt/VTK viewer: real coordinates; optional dependencies, unvalidated here."""
import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication,QMainWindow,QFileDialog,QDockWidget,QTreeWidget,QTreeWidgetItem,QPlainTextEdit,QMessageBox
from PySide6.QtCore import Qt
from vtkmodules.qt.QVTKRenderWindowInteractor import QVTKRenderWindowInteractor
from vtkmodules.vtkCommonDataModel import vtkMolecule
from vtkmodules.vtkDomainsChemistryOpenGL2 import vtkOpenGLMoleculeMapper
from vtkmodules.vtkRenderingCore import vtkActor,vtkRenderer
import vtkmodules.vtkRenderingOpenGL2
from .core import load,distance
import json
# Explicit illustrative covalent radii (Å), not a general bond-order model.
RADII={1:.31,6:.76,7:.71,8:.66,9:.57,11:1.66,13:1.21,14:1.11,15:1.07,16:1.05,17:1.02}
class Window(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle('LQCViw — protótipo experimental'); self.resize(1250,800)
        self.view=QVTKRenderWindowInteractor(self); self.setCentralWidget(self.view); self.renderer=vtkRenderer(); self.renderer.SetBackground(1,1,1); self.view.GetRenderWindow().AddRenderer(self.renderer)
        self.tree=QTreeWidget(); self.tree.setHeaderLabel('Projeto'); self.props=QPlainTextEdit(); self.props.setReadOnly(True)
        for title,widget,side in [('Arquivos',self.tree,Qt.DockWidgetArea.LeftDockWidgetArea),('Propriedades',self.props,Qt.DockWidgetArea.RightDockWidgetArea)]:
            dock=QDockWidget(title,self); dock.setWidget(widget); self.addDockWidget(side,dock)
        for label in ['Editor','Arquivos','Visualizador','Análise','Ferramentas','Ajuda']:
            menu=self.menuBar().addMenu(label)
            if label=='Arquivos': menu.addAction('Abrir…',self.open_file)
            if label=='Visualizador': menu.addAction('Ajustar à janela',self.reset_camera)
            if label=='Ajuda': menu.addAction('Sobre',lambda: QMessageBox.information(self,'LQCViw','Protótipo: XYZ, estrutura e propriedades. Demais módulos em desenvolvimento.'))
        self.statusBar().showMessage('Protótipo — ligações inferidas por distância, sem ordem química validada'); self.view.Initialize()
    def reset_camera(self): self.renderer.ResetCamera(); self.view.GetRenderWindow().Render()
    def open_file(self):
        name,_=QFileDialog.getOpenFileName(self,'Abrir cálculo','','Arquivos (*.xyz *.out *.log *.fchk);;Todos (*)')
        if name: self.show_file(name)
    def show_file(self,path):
        try:
            c=load(path); r=c.coords_angstrom[-1]; mol=vtkMolecule()
            for z,xyz in zip(c.atomic_numbers,r): mol.AppendAtom(int(z),*map(float,xyz))
            # Quadratic heuristic only for small prototype; replace by cell list before large-scale usage.
            if len(r)<=2000:
                for i in range(len(r)):
                    for j in range(i):
                        a,b=int(c.atomic_numbers[i]),int(c.atomic_numbers[j]); d=distance(r[i],r[j]);
                        if a in RADII and b in RADII and .3<d<=1.2*(RADII[a]+RADII[b]): mol.AppendBond(i,j,1)
            mapper=vtkOpenGLMoleculeMapper(); mapper.SetInputData(mol); mapper.UseBallAndStickSettings(); actor=vtkActor(); actor.SetMapper(mapper); self.renderer.RemoveAllViewProps(); self.renderer.AddActor(actor); self.reset_camera()
            self.tree.addTopLevelItem(QTreeWidgetItem([Path(path).name])); self.props.setPlainText(json.dumps({'motor':c.engine,'átomos':len(r),'quadros':len(c.coords_angstrom),'status':c.status,'propriedades':c.properties},indent=2,ensure_ascii=False)); self.statusBar().showMessage('Ligações inferidas (heurística parcial); estrutura final')
        except Exception as e: QMessageBox.warning(self,'Erro de leitura',str(e))
def main():
    app=QApplication(sys.argv); w=Window(); w.show();
    if len(sys.argv)>1: w.show_file(sys.argv[1])
    sys.exit(app.exec())
if __name__=='__main__': main()
