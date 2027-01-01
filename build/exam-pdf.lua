-- PDF rendering rules for the sensorveiledning (one source: exams/<year>/exam_solution.org).
-- Used only by export_exam_pdf.sh; the HTML/site build is unaffected.
--
--  * #+begin_goodanswer / #+begin_examplesolution  -> framed LaTeX boxes
--    (titles come from the environments defined in exam-pdf-preamble.tex)
--  * hyperlinks -> plain text: a print grading doc doesn't need live links to
--    the student book; the framework names carry the weight.

local box_env = {
  goodanswer = "goodanswerbox",
  examplesolution = "examplesolutionbox",
}

function Div(el)
  for cls, env in pairs(box_env) do
    if el.classes:includes(cls) then
      local blocks = el.content
      table.insert(blocks, 1, pandoc.RawBlock("latex", "\\begin{" .. env .. "}"))
      table.insert(blocks, pandoc.RawBlock("latex", "\\end{" .. env .. "}"))
      return blocks
    end
  end
  return nil
end

function Link(el)
  -- drop the URL, keep the visible text
  return el.content
end

function Table(el)
  -- Keep short tables from splitting across a page: reserve enough vertical
  -- space that longtable starts on a fresh page if the current one is nearly
  -- full. (The solution's only table is a handful of rows.)
  return { pandoc.RawBlock("latex", "\\needspace{12\\baselineskip}"), el }
end
