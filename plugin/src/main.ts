import {Plugin, Notice} from "obsidian"
import {Notes} from "./notes";

export default class SecondBrain extends Plugin {
    onload(){
        new Notice("Hot Reload werkt!")
        let vault = this.app.vault.getAllLoadedFiles()
        let files = this.app.vault.getMarkdownFiles()
        const notes = new Notes(this.app.vault, "00 - inbox(test)")
        console.log(notes.getInboxNotes())
    }

    onunload() {
        console.log("Second Brain is uitgeschakeld")
    }
}